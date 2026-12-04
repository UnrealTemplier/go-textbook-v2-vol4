package step02

import (
	"bytes"
	"encoding/json"
	"errors"
	"fmt"
	"slices"
	"sync"
)

// Role задаёт роль узла в алгоритме консенсуса Raft.
type Role uint8

const (
	RoleFollower Role = iota
	RoleCandidate
	RoleLeader
)

func (r Role) String() string {
	switch r {
	case RoleFollower:
		return "Follower"
	case RoleCandidate:
		return "Candidate"
	case RoleLeader:
		return "Leader"
	default:
		return "Unknown"
	}
}

var (
	ErrNotLeader   = errors.New("raft: node is not leader")
	ErrKeyNotFound = errors.New("raft: key not found")
	ErrStaleRead   = errors.New("raft: cannot confirm leadership quorum")
)

// LogEntry описывает команду автомата состояний, реплицируемую по Raft.
type LogEntry struct {
	Index uint64
	Term  uint64
	Op    string // "SET" или "DEL"
	Key   string
	Value string
}

// Snapshot хранит сжатый снимок KV-автомата и границу отсечённого префикса журнала.
type Snapshot struct {
	LastIncludedIndex uint64
	LastIncludedTerm  uint64
	Data              []byte
}

type VoteRequest struct {
	Term         uint64
	CandidateID  string
	LastLogIndex uint64
	LastLogTerm  uint64
	PreVote      bool
}

type VoteResponse struct {
	Term        uint64
	VoteGranted bool
	PreVote     bool
}

type AppendEntriesRequest struct {
	Term         uint64
	LeaderID     string
	PrevLogIndex uint64
	PrevLogTerm  uint64
	Entries      []LogEntry
	LeaderCommit uint64
}

type AppendEntriesResponse struct {
	Term          uint64
	Success       bool
	ConflictTerm  uint64
	ConflictIndex uint64
	MatchIndex    uint64
}

type InstallSnapshotRequest struct {
	Term              uint64
	LeaderID          string
	LastIncludedIndex uint64
	LastIncludedTerm  uint64
	Data              []byte
}

type InstallSnapshotResponse struct {
	Term uint64
}

// Node реализует конечный автомат Raft с Pre-Vote и компактизацией журнала.
type Node struct {
	mu sync.Mutex

	id    string
	peers []string

	role        Role
	currentTerm uint64
	votedFor    string
	leaderID    string

	// Снимок состояния: индекс 0 логически соответствует snapshotIndex
	snapshotIndex uint64
	snapshotTerm  uint64
	log           []LogEntry // отсортированные записи с Index > snapshotIndex

	commitIndex uint64
	lastApplied uint64
	kv          map[string]string

	// Состояние лидера
	nextIndex  map[string]uint64
	matchIndex map[string]uint64
}

// NewNode создаёт узел Raft с заданным списком всех идентификаторов кластера.
func NewNode(id string, peers []string) *Node {
	return &Node{
		id:         id,
		peers:      slices.Clone(peers),
		role:       RoleFollower,
		kv:         make(map[string]string),
		nextIndex:  make(map[string]uint64),
		matchIndex: make(map[string]uint64),
	}
}

func (n *Node) ID() string { return n.id }

func (n *Node) Status() (role Role, term uint64, leaderID string, commitIdx uint64) {
	n.mu.Lock()
	defer n.mu.Unlock()
	return n.role, n.currentTerm, n.leaderID, n.commitIndex
}

func (n *Node) lastLogIndexAndTerm() (uint64, uint64) {
	if len(n.log) == 0 {
		return n.snapshotIndex, n.snapshotTerm
	}
	last := n.log[len(n.log)-1]
	return last.Index, last.Term
}

func (n *Node) termAt(index uint64) (uint64, bool) {
	if index == n.snapshotIndex {
		return n.snapshotTerm, true
	}
	if index < n.snapshotIndex {
		return 0, false
	}
	offset := int(index - n.snapshotIndex - 1)
	if offset < 0 || offset >= len(n.log) {
		return 0, false
	}
	return n.log[offset].Term, true
}

func (n *Node) entriesFrom(index uint64) []LogEntry {
	if index <= n.snapshotIndex {
		return nil
	}
	offset := int(index - n.snapshotIndex - 1)
	if offset < 0 || offset >= len(n.log) {
		return nil
	}
	return slices.Clone(n.log[offset:])
}

func (n *Node) isLogUpToDate(lastIdx, lastTerm uint64) bool {
	myLastIdx, myLastTerm := n.lastLogIndexAndTerm()
	if lastTerm != myLastTerm {
		return lastTerm > myLastTerm
	}
	return lastIdx >= myLastIdx
}

// BuildPreVote формирует запрос фазы Pre-Vote без увеличения currentTerm.
func (n *Node) BuildPreVote() VoteRequest {
	n.mu.Lock()
	defer n.mu.Unlock()
	lastIdx, lastTerm := n.lastLogIndexAndTerm()
	return VoteRequest{
		Term:         n.currentTerm + 1,
		CandidateID:  n.id,
		LastLogIndex: lastIdx,
		LastLogTerm:  lastTerm,
		PreVote:      true,
	}
}

// StartElection переводит узел в Candidate и увеличивает currentTerm после успешного Pre-Vote.
func (n *Node) StartElection() VoteRequest {
	n.mu.Lock()
	defer n.mu.Unlock()
	n.role = RoleCandidate
	n.currentTerm++
	n.votedFor = n.id
	n.leaderID = ""
	lastIdx, lastTerm := n.lastLogIndexAndTerm()
	return VoteRequest{
		Term:         n.currentTerm,
		CandidateID:  n.id,
		LastLogIndex: lastIdx,
		LastLogTerm:  lastTerm,
		PreVote:      false,
	}
}

// HandleVoteRequest обрабатывает RequestVote (включая Pre-Vote без смены терма).
func (n *Node) HandleVoteRequest(req VoteRequest) VoteResponse {
	n.mu.Lock()
	defer n.mu.Unlock()

	if req.PreVote {
		// В фазе Pre-Vote не обновляем currentTerm и не сбрасываем votedFor.
		if req.Term <= n.currentTerm {
			return VoteResponse{Term: n.currentTerm, VoteGranted: false, PreVote: true}
		}
		granted := n.isLogUpToDate(req.LastLogIndex, req.LastLogTerm)
		return VoteResponse{Term: n.currentTerm, VoteGranted: granted, PreVote: true}
	}

	if req.Term < n.currentTerm {
		return VoteResponse{Term: n.currentTerm, VoteGranted: false}
	}
	if req.Term > n.currentTerm {
		n.currentTerm = req.Term
		n.role = RoleFollower
		n.votedFor = ""
		n.leaderID = ""
	}
	if (n.votedFor == "" || n.votedFor == req.CandidateID) && n.isLogUpToDate(req.LastLogIndex, req.LastLogTerm) {
		n.votedFor = req.CandidateID
		return VoteResponse{Term: n.currentTerm, VoteGranted: true}
	}
	return VoteResponse{Term: n.currentTerm, VoteGranted: false}
}

// BecomeLeader переводит кандидата в лидера и инициализирует nextIndex/matchIndex.
func (n *Node) BecomeLeader() {
	n.mu.Lock()
	defer n.mu.Unlock()
	n.role = RoleLeader
	n.leaderID = n.id
	lastIdx, _ := n.lastLogIndexAndTerm()
	for _, p := range n.peers {
		if p == n.id {
			n.matchIndex[p] = lastIdx
			n.nextIndex[p] = lastIdx + 1
			continue
		}
		n.nextIndex[p] = lastIdx + 1
		n.matchIndex[p] = 0
	}
}

// Propose добавляет новую запись в журнал лидера.
func (n *Node) Propose(op, key, val string) (LogEntry, error) {
	n.mu.Lock()
	defer n.mu.Unlock()
	if n.role != RoleLeader {
		return LogEntry{}, ErrNotLeader
	}
	lastIdx, _ := n.lastLogIndexAndTerm()
	entry := LogEntry{
		Index: lastIdx + 1,
		Term:  n.currentTerm,
		Op:    op,
		Key:   key,
		Value: val,
	}
	n.log = append(n.log, entry)
	n.matchIndex[n.id] = entry.Index
	n.nextIndex[n.id] = entry.Index + 1
	return entry, nil
}

// HandleAppendEntries обрабатывает репликацию записей и heartbeat от лидера.
func (n *Node) HandleAppendEntries(req AppendEntriesRequest) AppendEntriesResponse {
	n.mu.Lock()
	defer n.mu.Unlock()

	if req.Term < n.currentTerm {
		return AppendEntriesResponse{Term: n.currentTerm, Success: false}
	}
	if req.Term > n.currentTerm {
		n.currentTerm = req.Term
		n.votedFor = ""
	}
	n.role = RoleFollower
	n.leaderID = req.LeaderID

	if req.PrevLogIndex < n.snapshotIndex {
		return AppendEntriesResponse{
			Term:          n.currentTerm,
			Success:       false,
			ConflictIndex: n.snapshotIndex + 1,
		}
	}

	prevTerm, ok := n.termAt(req.PrevLogIndex)
	if !ok {
		lastIdx, _ := n.lastLogIndexAndTerm()
		return AppendEntriesResponse{
			Term:          n.currentTerm,
			Success:       false,
			ConflictIndex: lastIdx + 1,
		}
	}
	if prevTerm != req.PrevLogTerm {
		firstIdx := req.PrevLogIndex
		for firstIdx > n.snapshotIndex+1 {
			t, exists := n.termAt(firstIdx - 1)
			if !exists || t != prevTerm {
				break
			}
			firstIdx--
		}
		return AppendEntriesResponse{
			Term:          n.currentTerm,
			Success:       false,
			ConflictTerm:  prevTerm,
			ConflictIndex: firstIdx,
		}
	}

	// Сверяем суффикс журнала и отрезаем конфликтующие хвосты.
	for i, entry := range req.Entries {
		curTerm, exists := n.termAt(entry.Index)
		if exists && curTerm != entry.Term {
			offset := int(entry.Index - n.snapshotIndex - 1)
			n.log = n.log[:offset]
			exists = false
		}
		if !exists {
			n.log = append(n.log, req.Entries[i:]...)
			break
		}
	}

	if req.LeaderCommit > n.commitIndex {
		lastIdx, _ := n.lastLogIndexAndTerm()
		n.commitIndex = min(req.LeaderCommit, lastIdx)
		n.applyCommittedLocked()
	}

	lastIdx, _ := n.lastLogIndexAndTerm()
	return AppendEntriesResponse{
		Term:       n.currentTerm,
		Success:    true,
		MatchIndex: lastIdx,
	}
}

// HandleInstallSnapshot восстанавливает автомат из снапшота лидера, если узел сильно отстал.
func (n *Node) HandleInstallSnapshot(req InstallSnapshotRequest) InstallSnapshotResponse {
	n.mu.Lock()
	defer n.mu.Unlock()

	if req.Term < n.currentTerm {
		return InstallSnapshotResponse{Term: n.currentTerm}
	}
	if req.Term > n.currentTerm {
		n.currentTerm = req.Term
		n.votedFor = ""
	}
	n.role = RoleFollower
	n.leaderID = req.LeaderID

	if req.LastIncludedIndex <= n.snapshotIndex {
		return InstallSnapshotResponse{Term: n.currentTerm}
	}

	var restored map[string]string
	if err := json.Unmarshal(req.Data, &restored); err != nil {
		return InstallSnapshotResponse{Term: n.currentTerm}
	}
	n.kv = restored
	n.snapshotIndex = req.LastIncludedIndex
	n.snapshotTerm = req.LastIncludedTerm
	n.commitIndex = max(n.commitIndex, req.LastIncludedIndex)
	n.lastApplied = max(n.lastApplied, req.LastIncludedIndex)

	// Удаляем префикс журнала, покрытый снапшотом.
	kept := n.entriesFrom(req.LastIncludedIndex + 1)
	n.log = kept
	return InstallSnapshotResponse{Term: n.currentTerm}
}

// CompactSnapshot создаёт снапшот до appliedIndex и усекает старый журнал WAL.
func (n *Node) CompactSnapshot(uptoIndex uint64) (Snapshot, error) {
	n.mu.Lock()
	defer n.mu.Unlock()

	if uptoIndex <= n.snapshotIndex || uptoIndex > n.lastApplied {
		return Snapshot{}, fmt.Errorf("raft: invalid snapshot index %d (applied=%d, snap=%d)", uptoIndex, n.lastApplied, n.snapshotIndex)
	}
	term, ok := n.termAt(uptoIndex)
	if !ok {
		return Snapshot{}, fmt.Errorf("raft: missing term at index %d", uptoIndex)
	}
	data, err := json.Marshal(n.kv)
	if err != nil {
		return Snapshot{}, err
	}
	kept := n.entriesFrom(uptoIndex + 1)
	n.snapshotIndex = uptoIndex
	n.snapshotTerm = term
	n.log = kept
	return Snapshot{
		LastIncludedIndex: uptoIndex,
		LastIncludedTerm:  term,
		Data:              data,
	}, nil
}

func (n *Node) applyCommittedLocked() {
	for n.lastApplied < n.commitIndex {
		n.lastApplied++
		offset := int(n.lastApplied - n.snapshotIndex - 1)
		if offset < 0 || offset >= len(n.log) {
			continue
		}
		e := n.log[offset]
		switch e.Op {
		case "SET":
			n.kv[e.Key] = e.Value
		case "DEL":
			delete(n.kv, e.Key)
		}
	}
}

// LocalGet читает значение напрямую из локальной машины состояний (без проверки кворума).
func (n *Node) LocalGet(key string) (string, bool) {
	n.mu.Lock()
	defer n.mu.Unlock()
	v, ok := n.kv[key]
	return v, ok
}

// LogLen возвращает число записей, оставшихся в оперативном журнале после снапшота.
func (n *Node) LogLen() int {
	n.mu.Lock()
	defer n.mu.Unlock()
	return len(n.log)
}

// Cluster объединяет набор узлов Raft и матрицу связности для детерминированного прогона.
type Cluster struct {
	mu      sync.Mutex
	nodes   map[string]*Node
	order   []string
	blocked map[string]map[string]bool
}

// NewCluster создаёт кластер из n узлов с заданными именами.
func NewCluster(ids []string) *Cluster {
	c := &Cluster{
		nodes:   make(map[string]*Node, len(ids)),
		order:   slices.Clone(ids),
		blocked: make(map[string]map[string]bool),
	}
	for _, id := range ids {
		c.nodes[id] = NewNode(id, ids)
	}
	return c
}

func (c *Cluster) Node(id string) *Node { return c.nodes[id] }

func (c *Cluster) Partition(groupA, groupB []string) {
	c.mu.Lock()
	defer c.mu.Unlock()
	for _, a := range groupA {
		if c.blocked[a] == nil {
			c.blocked[a] = make(map[string]bool)
		}
		for _, b := range groupB {
			if c.blocked[b] == nil {
				c.blocked[b] = make(map[string]bool)
			}
			c.blocked[a][b] = true
			c.blocked[b][a] = true
		}
	}
}

func (c *Cluster) Heal() {
	c.mu.Lock()
	defer c.mu.Unlock()
	clear(c.blocked)
}

func (c *Cluster) canReach(from, to string) bool {
	c.mu.Lock()
	defer c.mu.Unlock()
	return !c.blocked[from][to]
}

// Elect запускает выборы с фазой Pre-Vote на узле candidateID.
func (c *Cluster) Elect(candidateID string) bool {
	cand := c.nodes[candidateID]
	if cand == nil {
		return false
	}
	quorum := len(c.order)/2 + 1

	// Фаза 1: Pre-Vote (без увеличения currentTerm при отказе)
	preReq := cand.BuildPreVote()
	preVotes := 1
	for _, peerID := range c.order {
		if peerID == candidateID || !c.canReach(candidateID, peerID) {
			continue
		}
		resp := c.nodes[peerID].HandleVoteRequest(preReq)
		if resp.VoteGranted {
			preVotes++
		}
	}
	if preVotes < quorum {
		return false
	}

	// Фаза 2: Реальные выборы
	req := cand.StartElection()
	votes := 1
	for _, peerID := range c.order {
		if peerID == candidateID || !c.canReach(candidateID, peerID) {
			continue
		}
		resp := c.nodes[peerID].HandleVoteRequest(req)
		if resp.Term > req.Term {
			cand.mu.Lock()
			if resp.Term > cand.currentTerm {
				cand.currentTerm = resp.Term
				cand.role = RoleFollower
				cand.votedFor = ""
			}
			cand.mu.Unlock()
			return false
		}
		if resp.VoteGranted {
			votes++
		}
	}
	if votes >= quorum {
		cand.BecomeLeader()
		c.Replicate(candidateID)
		return true
	}
	return false
}

// Replicate синхронизирует журнал или снапшот от лидера к достижимым подписчикам и двигает commitIndex.
func (c *Cluster) Replicate(leaderID string) {
	leader := c.nodes[leaderID]
	if leader == nil {
		return
	}
	quorum := len(c.order)/2 + 1

	for _, peerID := range c.order {
		if peerID == leaderID || !c.canReach(leaderID, peerID) {
			continue
		}
		for {
			leader.mu.Lock()
			if leader.role != RoleLeader {
				leader.mu.Unlock()
				return
			}
			nextIdx := leader.nextIndex[peerID]
			if nextIdx <= leader.snapshotIndex {
				// Отстающий узел нуждается в передаче снапшота
				snapData, _ := json.Marshal(leader.kv)
				snapReq := InstallSnapshotRequest{
					Term:              leader.currentTerm,
					LeaderID:          leader.id,
					LastIncludedIndex: leader.snapshotIndex,
					LastIncludedTerm:  leader.snapshotTerm,
					Data:              bytes.Clone(snapData),
				}
				leader.mu.Unlock()

				snapResp := c.nodes[peerID].HandleInstallSnapshot(snapReq)
				leader.mu.Lock()
				if snapResp.Term > leader.currentTerm {
					leader.currentTerm = snapResp.Term
					leader.role = RoleFollower
					leader.votedFor = ""
					leader.mu.Unlock()
					return
				}
				leader.nextIndex[peerID] = snapReq.LastIncludedIndex + 1
				leader.matchIndex[peerID] = snapReq.LastIncludedIndex
				leader.mu.Unlock()
				continue
			}

			prevIdx := nextIdx - 1
			prevTerm, _ := leader.termAt(prevIdx)
			entries := leader.entriesFrom(nextIdx)
			req := AppendEntriesRequest{
				Term:         leader.currentTerm,
				LeaderID:     leader.id,
				PrevLogIndex: prevIdx,
				PrevLogTerm:  prevTerm,
				Entries:      entries,
				LeaderCommit: leader.commitIndex,
			}
			leader.mu.Unlock()

			resp := c.nodes[peerID].HandleAppendEntries(req)
			leader.mu.Lock()
			if resp.Term > leader.currentTerm {
				leader.currentTerm = resp.Term
				leader.role = RoleFollower
				leader.votedFor = ""
				leader.mu.Unlock()
				return
			}
			if resp.Success {
				leader.matchIndex[peerID] = resp.MatchIndex
				leader.nextIndex[peerID] = resp.MatchIndex + 1
				leader.mu.Unlock()
				break
			}
			if resp.ConflictIndex > 0 {
				leader.nextIndex[peerID] = resp.ConflictIndex
			} else if leader.nextIndex[peerID] > 1 {
				leader.nextIndex[peerID]--
			}
			leader.mu.Unlock()
		}
	}

	// Вычисляем новый commitIndex как кворумную медиану matchIndex текущего терма.
	leader.mu.Lock()
	if leader.role != RoleLeader {
		leader.mu.Unlock()
		return
	}
	matches := make([]uint64, 0, len(c.order))
	for _, id := range c.order {
		matches = append(matches, leader.matchIndex[id])
	}
	slices.Sort(matches)
	candidateCommit := matches[len(matches)-quorum]
	if candidateCommit > leader.commitIndex {
		if t, ok := leader.termAt(candidateCommit); ok && t == leader.currentTerm {
			leader.commitIndex = candidateCommit
			leader.applyCommittedLocked()
		}
	}
	leaderCommit := leader.commitIndex
	leaderTerm := leader.currentTerm
	leader.mu.Unlock()

	// Доносим обновлённый commitIndex до подписчиков
	for _, peerID := range c.order {
		if peerID == leaderID || !c.canReach(leaderID, peerID) {
			continue
		}
		leader.mu.Lock()
		nextIdx := leader.nextIndex[peerID]
		prevIdx := nextIdx - 1
		prevTerm, _ := leader.termAt(prevIdx)
		leader.mu.Unlock()

		c.nodes[peerID].HandleAppendEntries(AppendEntriesRequest{
			Term:         leaderTerm,
			LeaderID:     leaderID,
			PrevLogIndex: prevIdx,
			PrevLogTerm:  prevTerm,
			LeaderCommit: leaderCommit,
		})
	}
}

// Put записывает значение через лидера и реплицирует до достижения кворума.
func (c *Cluster) Put(leaderID, key, value string) error {
	leader := c.nodes[leaderID]
	if leader == nil {
		return ErrNotLeader
	}
	entry, err := leader.Propose("SET", key, value)
	if err != nil {
		return err
	}
	c.Replicate(leaderID)
	_, _, _, committed := leader.Status()
	if committed < entry.Index {
		return ErrStaleRead
	}
	return nil
}

// ReadIndex выполняет линеаризуемое чтение: сначала подтверждает кворум лидера.
func (c *Cluster) ReadIndex(leaderID, key string) (string, error) {
	leader := c.nodes[leaderID]
	if leader == nil {
		return "", ErrNotLeader
	}
	role, term, _, _ := leader.Status()
	if role != RoleLeader {
		return "", ErrNotLeader
	}

	acks := 1
	quorum := len(c.order)/2 + 1
	for _, peerID := range c.order {
		if peerID == leaderID || !c.canReach(leaderID, peerID) {
			continue
		}
		leader.mu.Lock()
		prevIdx, prevTerm := leader.lastLogIndexAndTerm()
		commitIdx := leader.commitIndex
		leader.mu.Unlock()

		resp := c.nodes[peerID].HandleAppendEntries(AppendEntriesRequest{
			Term:         term,
			LeaderID:     leaderID,
			PrevLogIndex: prevIdx,
			PrevLogTerm:  prevTerm,
			LeaderCommit: commitIdx,
		})
		if resp.Term > term {
			return "", ErrNotLeader
		}
		if resp.Success {
			acks++
		}
	}
	if acks < quorum {
		return "", ErrStaleRead
	}
	val, ok := leader.LocalGet(key)
	if !ok {
		return "", ErrKeyNotFound
	}
	return val, nil
}
