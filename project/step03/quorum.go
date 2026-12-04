package step03

import (
	"context"
	"errors"
	"fmt"
	"maps"
	"sync"
)

var (
	ErrQuorumNotReached = errors.New("quorum: required acknowledgments not reached")
	ErrReplicaBehind    = errors.New("quorum: replica LSN behind client watermark")
)

// QuorumSize вычисляет строгое большинство от общего числа узлов (лидер + реплики).
// Ошибка в наивных реализациях: брать len(replicas)/2 + 1 без учёта самого лидера.
func QuorumSize(totalNodes int) int {
	if totalNodes <= 0 {
		return 0
	}
	return totalNodes/2 + 1
}

type VersionedValue struct {
	Value     string
	Version   uint64
	UpdatedBy string
}

type Replica struct {
	mu   sync.RWMutex
	id   string
	lsn  uint64
	data map[string]VersionedValue
	down bool
}

func NewReplica(id string) *Replica {
	return &Replica{id: id, data: make(map[string]VersionedValue)}
}

func (r *Replica) SetDown(down bool) {
	r.mu.Lock()
	defer r.mu.Unlock()
	r.down = down
}

func (r *Replica) Put(ctx context.Context, key string, val VersionedValue) error {
	if err := ctx.Err(); err != nil {
		return err
	}
	r.mu.Lock()
	defer r.mu.Unlock()
	if r.down {
		return fmt.Errorf("replica %s unavailable", r.id)
	}
	cur, ok := r.data[key]
	if !ok || val.Version > cur.Version || (val.Version == cur.Version && val.UpdatedBy > cur.UpdatedBy) {
		r.data[key] = val
	}
	r.lsn = max(r.lsn, val.Version)
	return nil
}

func (r *Replica) Get(ctx context.Context, key string) (VersionedValue, bool, error) {
	if err := ctx.Err(); err != nil {
		return VersionedValue{}, false, err
	}
	r.mu.RLock()
	defer r.mu.RUnlock()
	if r.down {
		return VersionedValue{}, false, fmt.Errorf("replica %s unavailable", r.id)
	}
	v, ok := r.data[key]
	return v, ok, nil
}

func (r *Replica) LSN() uint64 {
	r.mu.RLock()
	defer r.mu.RUnlock()
	return r.lsn
}

// QuorumCluster моделирует динамо-подобное хранилище с настраиваемыми N, W и R.
type QuorumCluster struct {
	replicas []*Replica
	w        int
	r        int
	seq      uint64
	mu       sync.Mutex
	bgWG     sync.WaitGroup
}

func NewQuorumCluster(replicas []*Replica, w, r int) *QuorumCluster {
	return &QuorumCluster{replicas: replicas, w: w, r: r}
}

// WaitBackground ожидает завершения фоновой репликации на N-W узлов (полезно в тестах).
func (c *QuorumCluster) WaitBackground() {
	c.bgWG.Wait()
}

// Write рассылает запись всем N узлам, возвращает успех после W подтверждений,
// но НЕ отменяет фоновую дорепликацию на оставшиеся N-W узлы.
func (c *QuorumCluster) Write(ctx context.Context, coordinatorID, key, value string) (uint64, error) {
	c.mu.Lock()
	c.seq++
	ver := c.seq
	c.mu.Unlock()

	vv := VersionedValue{Value: value, Version: ver, UpdatedBy: coordinatorID}
	bgCtx := context.WithoutCancel(ctx)
	results := make(chan error, len(c.replicas))

	for _, rep := range c.replicas {
		c.bgWG.Add(1)
		go func(r *Replica) {
			defer c.bgWG.Done()
			results <- r.Put(bgCtx, key, vv)
		}(rep)
	}

	acks := 0
	for range len(c.replicas) {
		select {
		case err := <-results:
			if err == nil {
				acks++
				if acks >= c.w {
					return ver, nil
				}
			}
		case <-ctx.Done():
			return 0, ctx.Err()
		}
	}
	return 0, fmt.Errorf("%w: got %d, need %d", ErrQuorumNotReached, acks, c.w)
}

type nodeRead struct {
	replica *Replica
	val     VersionedValue
	found   bool
}

// ReadWithRepair собирает ответы минимум R реплик, выбирает самую свежую версию
// и ремонтирует ВСЕ отставшие узлы (включая узлы с равной старой меткой).
func (c *QuorumCluster) ReadWithRepair(ctx context.Context, key string) (VersionedValue, []string, error) {
	type res struct {
		nr  nodeRead
		err error
	}
	ch := make(chan res, len(c.replicas))
	for _, rep := range c.replicas {
		go func(r *Replica) {
			v, ok, err := r.Get(ctx, key)
			ch <- res{nr: nodeRead{replica: r, val: v, found: ok}, err: err}
		}(rep)
	}

	collected := make([]nodeRead, 0, len(c.replicas))
	for range len(c.replicas) {
		select {
		case r := <-ch:
			if r.err == nil {
				collected = append(collected, r.nr)
			}
		case <-ctx.Done():
			return VersionedValue{}, nil, ctx.Err()
		}
	}

	if len(collected) < c.r {
		return VersionedValue{}, nil, fmt.Errorf("%w: got %d reads, need %d", ErrQuorumNotReached, len(collected), c.r)
	}

	var latest VersionedValue
	hasLatest := false
	for _, item := range collected {
		if !item.found {
			continue
		}
		if !hasLatest || item.val.Version > latest.Version ||
			(item.val.Version == latest.Version && item.val.UpdatedBy > latest.UpdatedBy) {
			latest = item.val
			hasLatest = true
		}
	}
	if !hasLatest {
		return VersionedValue{}, nil, nil
	}

	// Второй проход: чиним абсолютно все ответившие реплики, отставшие от latest.Version.
	var repaired []string
	for _, item := range collected {
		if !item.found || item.val.Version < latest.Version {
			if err := item.replica.Put(context.WithoutCancel(ctx), key, latest); err == nil {
				repaired = append(repaired, item.replica.id)
			}
		}
	}
	return latest, repaired, nil
}

// ReadYourWritesRouter маршрутизирует чтение на реплику, только если её uint64 LSN >= minLSN.
func ReadYourWrites(ctx context.Context, primary, replica *Replica, key string, minLSN uint64) (VersionedValue, string, error) {
	if replica.LSN() >= minLSN {
		v, ok, err := replica.Get(ctx, key)
		if err == nil && ok {
			return v, replica.id, nil
		}
	}
	v, _, err := primary.Get(ctx, key)
	if err != nil {
		return VersionedValue{}, "", err
	}
	return v, primary.id, nil
}

// CausalOrder описывает результат сравнения двух векторных часов.
type CausalOrder int

const (
	OrderEqual CausalOrder = iota
	OrderBefore
	OrderAfter
	OrderConcurrent
)

// VectorClock отслеживает причинно-следственные связи без копирования sync.RWMutex (copylocks-safe).
type VectorClock struct {
	mu     sync.RWMutex
	nodeID string
	vc     map[string]uint64
}

func NewVectorClock(nodeID string) *VectorClock {
	return &VectorClock{nodeID: nodeID, vc: make(map[string]uint64)}
}

func (v *VectorClock) Increment() {
	v.mu.Lock()
	defer v.mu.Unlock()
	v.vc[v.nodeID]++
}

// Snapshot возвращает изолированную копию карты счётчиков, избегая копирования мьютекса.
func (v *VectorClock) Snapshot() map[string]uint64 {
	v.mu.RLock()
	defer v.mu.RUnlock()
	return maps.Clone(v.vc)
}

func (v *VectorClock) Merge(other *VectorClock) {
	if other == nil || other == v {
		return
	}
	snap := other.Snapshot()
	v.mu.Lock()
	defer v.mu.Unlock()
	for node, cnt := range snap {
		if cnt > v.vc[node] {
			v.vc[node] = cnt
		}
	}
}

func (v *VectorClock) Compare(other *VectorClock) CausalOrder {
	a := v.Snapshot()
	b := other.Snapshot()

	less, greater := false, false
	keys := make(map[string]struct{}, len(a)+len(b))
	for k := range a {
		keys[k] = struct{}{}
	}
	for k := range b {
		keys[k] = struct{}{}
	}
	for k := range keys {
		va, vb := a[k], b[k]
		if va < vb {
			less = true
		} else if va > vb {
			greater = true
		}
	}
	switch {
	case !less && !greater:
		return OrderEqual
	case less && !greater:
		return OrderBefore
	case greater && !less:
		return OrderAfter
	default:
		return OrderConcurrent
	}
}

// GCounter — Grow-Only Counter CRDT; слияние идёт через снимок StateCopy без AB-BA deadlock.
type GCounter struct {
	mu     sync.RWMutex
	nodeID string
	state  map[string]uint64
}

func NewGCounter(nodeID string) *GCounter {
	return &GCounter{nodeID: nodeID, state: make(map[string]uint64)}
}

func (g *GCounter) Inc(delta uint64) {
	g.mu.Lock()
	defer g.mu.Unlock()
	g.state[g.nodeID] += delta
}

func (g *GCounter) Value() uint64 {
	g.mu.RLock()
	defer g.mu.RUnlock()
	var sum uint64
	for _, v := range g.state {
		sum += v
	}
	return sum
}

func (g *GCounter) StateCopy() map[string]uint64 {
	g.mu.RLock()
	defer g.mu.RUnlock()
	return maps.Clone(g.state)
}

func (g *GCounter) Merge(other *GCounter) {
	if other == nil || other == g {
		return
	}
	remote := other.StateCopy()
	g.mu.Lock()
	defer g.mu.Unlock()
	for node, val := range remote {
		if val > g.state[node] {
			g.state[node] = val
		}
	}
}

// PNCounter — Positive-Negative Counter CRDT из двух G-Counter.
type PNCounter struct {
	pos *GCounter
	neg *GCounter
}

func NewPNCounter(nodeID string) *PNCounter {
	return &PNCounter{pos: NewGCounter(nodeID), neg: NewGCounter(nodeID)}
}

func (p *PNCounter) Inc(delta uint64) { p.pos.Inc(delta) }
func (p *PNCounter) Dec(delta uint64) { p.neg.Inc(delta) }

func (p *PNCounter) Value() int64 {
	return int64(p.pos.Value()) - int64(p.neg.Value())
}

func (p *PNCounter) Merge(other *PNCounter) {
	if other == nil {
		return
	}
	p.pos.Merge(other.pos)
	p.neg.Merge(other.neg)
}
