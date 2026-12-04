package step01

import (
	"context"
	"errors"
	"sync"
	"testing"
	"time"
)

func TestNetworkPartitionAndHeal(t *testing.T) {
	t.Parallel()
	net := NewNetwork(42, LinkPolicy{})
	chA := net.Register("node-a", 8)
	chB := net.Register("node-b", 8)
	_ = net.Register("node-c", 8)

	ctx := context.Background()
	if err := net.Send(ctx, "node-a", "node-b", []byte("ping")); err != nil {
		t.Fatalf("unexpected send error: %v", err)
	}
	select {
	case pkt := <-chB:
		if string(pkt.Payload) != "ping" || pkt.From != "node-a" {
			t.Fatalf("unexpected packet: %+v", pkt)
		}
	case <-time.After(time.Second):
		t.Fatal("timeout waiting for packet")
	}

	net.Partition([]string{"node-a"}, []string{"node-b", "node-c"})
	if err := net.Send(ctx, "node-a", "node-b", []byte("lost")); !errors.Is(err, ErrLinkPartitioned) {
		t.Fatalf("expected ErrLinkPartitioned, got %v", err)
	}

	net.BlockOneWay("node-b", "node-a")
	net.Heal()
	if err := net.Send(ctx, "node-b", "node-a", []byte("recovered")); err != nil {
		t.Fatalf("expected send after heal to succeed, got %v", err)
	}
	pkt := <-chA
	if string(pkt.Payload) != "recovered" {
		t.Fatalf("expected recovered, got %q", pkt.Payload)
	}
}

func TestHLCMonotonicityUnderClockDrift(t *testing.T) {
	t.Parallel()
	var wallA int64 = 1000
	var wallB int64 = 1250 // Узел B ушёл на 250 мс вперёд (clock drift)

	hlcA := NewHLC("node-a", func() int64 { return wallA })
	hlcB := NewHLC("node-b", func() int64 { return wallB })

	t1 := hlcA.Now()
	t2 := hlcA.Now()
	if Compare(t1, t2) >= 0 {
		t.Fatalf("expected t1 < t2, got %+v vs %+v", t1, t2)
	}

	// Событие на узле B с убежавшими часами
	tRemote := hlcB.Now()
	// Симулируем откат NTP назад на узле A
	wallA = 900
	tMerged := hlcA.Update(tRemote)
	if Compare(tRemote, tMerged) >= 0 {
		t.Fatalf("expected causal tMerged > tRemote, got %+v <= %+v", tMerged, tRemote)
	}
	if tMerged.WallMS != tRemote.WallMS {
		t.Fatalf("expected WallMS %d, got %d", tRemote.WallMS, tMerged.WallMS)
	}
}

func TestHLCConcurrentSafety(t *testing.T) {
	t.Parallel()
	hlc := NewHLC("node-1", nil)
	var wg sync.WaitGroup
	for range 16 {
		wg.Add(1)
		go func() {
			defer wg.Done()
			prev := hlc.Now()
			for range 50 {
				next := hlc.Now()
				if Compare(next, prev) <= 0 {
					t.Errorf("non-monotonic timestamp: prev=%+v next=%+v", prev, next)
				}
				prev = next
			}
		}()
	}
	wg.Wait()
}
