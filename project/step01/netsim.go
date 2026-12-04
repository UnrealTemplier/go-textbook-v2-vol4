package step01

import (
	"context"
	"errors"
	"math/rand/v2"
	"sync"
	"sync/atomic"
	"time"
)

var (
	// ErrNodeNotFound возвращается при обращении к незарегистрированному узлу.
	ErrNodeNotFound = errors.New("netsim: node not found")
	// ErrLinkPartitioned возвращается, когда связь между узлами разорвана политикой сети.
	ErrLinkPartitioned = errors.New("netsim: link partitioned")
	// ErrPacketDropped возвращается при вероятностной потере пакета.
	ErrPacketDropped = errors.New("netsim: packet dropped")
)

// Packet описывает сообщение, передаваемое между узлами симулированной сети.
type Packet struct {
	From    string
	To      string
	Payload []byte
	SentAt  time.Time
}

// LinkPolicy задаёт вероятностные потери и искусственную задержку доставки.
type LinkPolicy struct {
	DropProb float64
	MinDelay time.Duration
	MaxDelay time.Duration
}

// Network моделирует асинхронную сеть с потерями, задержками и сетевыми разрывами.
type Network struct {
	mu      sync.RWMutex
	rng     *rand.Rand
	inboxes map[string]chan Packet
	blocked map[string]map[string]bool
	policy  LinkPolicy
	dropped atomic.Int64
	sent    atomic.Int64
}

// NewNetwork создаёт детерминированный симулятор сети с заданным seed и политикой линка.
func NewNetwork(seed uint64, policy LinkPolicy) *Network {
	return &Network{
		rng:     rand.New(rand.NewPCG(seed, seed^0x9e3779b97f4a7c15)),
		inboxes: make(map[string]chan Packet),
		blocked: make(map[string]map[string]bool),
		policy:  policy,
	}
}

// Register регистрирует узел в сети и возвращает его буферизованный входящий канал.
func (n *Network) Register(nodeID string, bufSize int) <-chan Packet {
	n.mu.Lock()
	defer n.mu.Unlock()
	if ch, ok := n.inboxes[nodeID]; ok {
		return ch
	}
	if bufSize <= 0 {
		bufSize = 64
	}
	ch := make(chan Packet, bufSize)
	n.inboxes[nodeID] = ch
	return ch
}

// Partition изолирует группу узлов groupA от groupB в обоих направлениях.
func (n *Network) Partition(groupA, groupB []string) {
	n.mu.Lock()
	defer n.mu.Unlock()
	for _, a := range groupA {
		if n.blocked[a] == nil {
			n.blocked[a] = make(map[string]bool)
		}
		for _, b := range groupB {
			if n.blocked[b] == nil {
				n.blocked[b] = make(map[string]bool)
			}
			n.blocked[a][b] = true
			n.blocked[b][a] = true
		}
	}
}

// BlockOneWay разрывает однонаправленную связь from -> to (асимметричный разрыв).
func (n *Network) BlockOneWay(from, to string) {
	n.mu.Lock()
	defer n.mu.Unlock()
	if n.blocked[from] == nil {
		n.blocked[from] = make(map[string]bool)
	}
	n.blocked[from][to] = true
}

// Heal полностью восстанавливает связность между всеми узлами кластера.
func (n *Network) Heal() {
	n.mu.Lock()
	defer n.mu.Unlock()
	clear(n.blocked)
}

// Send отправляет копию payload от узла from к узлу to с учётом политики и разрывов.
func (n *Network) Send(ctx context.Context, from, to string, payload []byte) error {
	n.mu.Lock()
	inbox, ok := n.inboxes[to]
	if !ok {
		n.mu.Unlock()
		return ErrNodeNotFound
	}
	if n.blocked[from][to] {
		n.mu.Unlock()
		n.dropped.Add(1)
		return ErrLinkPartitioned
	}
	if n.policy.DropProb > 0 && n.rng.Float64() < n.policy.DropProb {
		n.mu.Unlock()
		n.dropped.Add(1)
		return ErrPacketDropped
	}
	delay := n.policy.MinDelay
	if n.policy.MaxDelay > n.policy.MinDelay {
		span := n.policy.MaxDelay - n.policy.MinDelay
		delay += time.Duration(n.rng.Int64N(int64(span)))
	}
	n.mu.Unlock()

	if delay > 0 {
		timer := time.NewTimer(delay)
		defer timer.Stop()
		select {
		case <-timer.C:
		case <-ctx.Done():
			return ctx.Err()
		}
	}

	copied := make([]byte, len(payload))
	copy(copied, payload)
	pkt := Packet{From: from, To: to, Payload: copied, SentAt: time.Now()}

	select {
	case inbox <- pkt:
		n.sent.Add(1)
		return nil
	case <-ctx.Done():
		return ctx.Err()
	}
}

// Stats возвращает число доставленных и отброшенных пакетов.
func (n *Network) Stats() (sent, dropped int64) {
	return n.sent.Load(), n.dropped.Load()
}

// Timestamp представляет гибридную логическую метку времени HLC.
type Timestamp struct {
	WallMS  int64
	Logical uint32
	NodeID  string
}

// Compare задаёт строгий линейный порядок двух меток HLC (-1, 0, +1).
func Compare(a, b Timestamp) int {
	if a.WallMS < b.WallMS {
		return -1
	}
	if a.WallMS > b.WallMS {
		return 1
	}
	if a.Logical < b.Logical {
		return -1
	}
	if a.Logical > b.Logical {
		return 1
	}
	if a.NodeID < b.NodeID {
		return -1
	}
	if a.NodeID > b.NodeID {
		return 1
	}
	return 0
}

// HLC реализует Hybrid Logical Clock с монотонным источником времени и защитой от дрейфа.
type HLC struct {
	mu      sync.Mutex
	nodeID  string
	physical func() int64
	last    Timestamp
}

// NewHLC создаёт гибридные часы; если physical == nil, используется time.Now().UnixMilli.
func NewHLC(nodeID string, physical func() int64) *HLC {
	if physical == nil {
		physical = func() int64 { return time.Now().UnixMilli() }
	}
	return &HLC{
		nodeID:   nodeID,
		physical: physical,
		last:     Timestamp{WallMS: physical(), NodeID: nodeID},
	}
}

// Now генерирует строго возрастающую метку времени для локального события.
func (c *HLC) Now() Timestamp {
	c.mu.Lock()
	defer c.mu.Unlock()

	pt := c.physical()
	if pt > c.last.WallMS {
		c.last = Timestamp{WallMS: pt, Logical: 0, NodeID: c.nodeID}
	} else {
		c.last.Logical++
	}
	return c.last
}

// Update синхронизирует локальные часы при получении сообщения с удалённой меткой remote.
func (c *HLC) Update(remote Timestamp) Timestamp {
	c.mu.Lock()
	defer c.mu.Unlock()

	pt := c.physical()
	maxWall := max(pt, c.last.WallMS, remote.WallMS)

	switch {
	case maxWall == c.last.WallMS && maxWall == remote.WallMS:
		c.last.Logical = max(c.last.Logical, remote.Logical) + 1
	case maxWall == c.last.WallMS:
		c.last.Logical++
	case maxWall == remote.WallMS:
		c.last.Logical = remote.Logical + 1
	default:
		c.last.Logical = 0
	}
	c.last.WallMS = maxWall
	c.last.NodeID = c.nodeID
	return c.last
}
