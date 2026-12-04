package step03

import (
	"context"
	"slices"
	"sync"
	"testing"
)

func TestQuorumSizeStrictMajority(t *testing.T) {
	t.Parallel()
	cases := map[int]int{1: 1, 2: 2, 3: 2, 4: 3, 5: 3}
	for total, want := range cases {
		if got := QuorumSize(total); got != want {
			t.Fatalf("QuorumSize(%d) = %d, want %d", total, got, want)
		}
	}
}

func TestReadWithRepairFixesAllTiedStaleReplicas(t *testing.T) {
	t.Parallel()
	r1 := NewReplica("r1")
	r2 := NewReplica("r2")
	r3 := NewReplica("r3")
	ctx := context.Background()

	// Две реплики застряли на одинаковой старой версии 10, а r3 имеет свежую 20.
	_ = r1.Put(ctx, "feature:flag", VersionedValue{Value: "off", Version: 10, UpdatedBy: "r1"})
	_ = r2.Put(ctx, "feature:flag", VersionedValue{Value: "off", Version: 10, UpdatedBy: "r1"})
	_ = r3.Put(ctx, "feature:flag", VersionedValue{Value: "on", Version: 20, UpdatedBy: "r3"})

	qc := NewQuorumCluster([]*Replica{r1, r2, r3}, 2, 2)
	val, repaired, err := qc.ReadWithRepair(ctx, "feature:flag")
	if err != nil {
		t.Fatalf("unexpected read error: %v", err)
	}
	if val.Value != "on" || val.Version != 20 {
		t.Fatalf("expected v20 on, got %+v", val)
	}
	slices.Sort(repaired)
	if !slices.Equal(repaired, []string{"r1", "r2"}) {
		t.Fatalf("expected both r1 and r2 to be repaired, got %v", repaired)
	}
}

func TestReadYourWritesUint64LSN(t *testing.T) {
	t.Parallel()
	primary := NewReplica("primary")
	replica := NewReplica("replica")
	ctx := context.Background()

	// В строках "100" < "20", в uint64 100 > 20.
	_ = primary.Put(ctx, "k", VersionedValue{Value: "v100", Version: 100, UpdatedBy: "p"})
	_ = replica.Put(ctx, "k", VersionedValue{Value: "v20", Version: 20, UpdatedBy: "p"})

	val, source, err := ReadYourWrites(ctx, primary, replica, "k", 100)
	if err != nil {
		t.Fatalf("unexpected error: %v", err)
	}
	if source != "primary" || val.Version != 100 {
		t.Fatalf("expected fallback to primary v100, got source=%s ver=%d", source, val.Version)
	}
}

func TestGCounterBidirectionalMergeNoDeadlock(t *testing.T) {
	t.Parallel()
	a := NewGCounter("node-a")
	b := NewGCounter("node-b")

	var wg sync.WaitGroup
	for range 20 {
		wg.Add(2)
		go func() {
			defer wg.Done()
			a.Inc(1)
			a.Merge(b)
		}()
		go func() {
			defer wg.Done()
			b.Inc(1)
			b.Merge(a)
		}()
	}
	wg.Wait()
	a.Merge(b)
	b.Merge(a)

	if a.Value() != 40 || b.Value() != 40 {
		t.Fatalf("expected converged counter 40, got a=%d b=%d", a.Value(), b.Value())
	}
}

func TestVectorClockCausality(t *testing.T) {
	t.Parallel()
	c1 := NewVectorClock("n1")
	c2 := NewVectorClock("n2")

	c1.Increment()
	c2.Increment()
	if c1.Compare(c2) != OrderConcurrent {
		t.Fatalf("expected concurrent vector clocks")
	}

	c2.Merge(c1)
	c2.Increment()
	if c1.Compare(c2) != OrderBefore {
		t.Fatalf("expected c1 before c2 after merge")
	}
}
