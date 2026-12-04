package step02

import (
	"errors"
	"fmt"
	"testing"
)

func TestPreVotePreventsIsolatedTermInflation(t *testing.T) {
	t.Parallel()
	c := NewCluster([]string{"n1", "n2", "n3"})
	if !c.Elect("n1") {
		t.Fatal("expected n1 to win initial election")
	}

	// Изолируем узел n3 в меньшинстве
	c.Partition([]string{"n3"}, []string{"n1", "n2"})
	if c.Elect("n3") {
		t.Fatal("isolated node n3 must not win election")
	}

	// Pre-Vote не даёт n3 накрутить свой терм
	_, term3, _, _ := c.Node("n3").Status()
	_, term1, _, _ := c.Node("n1").Status()
	if term3 != term1 {
		t.Fatalf("Pre-Vote failed: isolated node inflated term from %d to %d", term1, term3)
	}

	// После восстановления связи n1 остаётся лидером без лишних перевыборов
	c.Heal()
	if err := c.Put("n1", "config:mode", "prod"); err != nil {
		t.Fatalf("unexpected put error after heal: %v", err)
	}
	val, err := c.ReadIndex("n1", "config:mode")
	if err != nil || val != "prod" {
		t.Fatalf("expected prod, got val=%q err=%v", val, err)
	}
}

func TestPartitionFailoverAndLinearizableReadRejection(t *testing.T) {
	t.Parallel()
	c := NewCluster([]string{"n1", "n2", "n3"})
	if !c.Elect("n1") {
		t.Fatal("expected n1 to become leader")
	}
	if err := c.Put("n1", "balance:acct1", "1000"); err != nil {
		t.Fatalf("put failed: %v", err)
	}

	// Старый лидер n1 остаётся в меньшинстве
	c.Partition([]string{"n1"}, []string{"n2", "n3"})

	// Большинство избирает нового лидера n2 и принимает запись
	if !c.Elect("n2") {
		t.Fatal("expected n2 to win election in majority partition")
	}
	if err := c.Put("n2", "balance:acct1", "1500"); err != nil {
		t.Fatalf("put on new leader n2 failed: %v", err)
	}

	// Линеаризуемое чтение со старого изолированного лидера n1 обязано отказать (нет кворума)
	if _, err := c.ReadIndex("n1", "balance:acct1"); !errors.Is(err, ErrStaleRead) {
		t.Fatalf("expected ErrStaleRead from partitioned old leader, got %v", err)
	}
}

func TestLogCompactionAndInstallSnapshotCatchUp(t *testing.T) {
	t.Parallel()
	c := NewCluster([]string{"n1", "n2", "n3"})
	if !c.Elect("n1") {
		t.Fatal("expected n1 election")
	}

	// Отключаем n3 на время записи и компактизации
	c.Partition([]string{"n3"}, []string{"n1", "n2"})
	for i := 1; i <= 10; i++ {
		if err := c.Put("n1", fmt.Sprintf("k%d", i), fmt.Sprintf("v%d", i)); err != nil {
			t.Fatalf("put %d failed: %v", i, err)
		}
	}

	// Лидер сжимает журнал до индекса 8
	snap, err := c.Node("n1").CompactSnapshot(8)
	if err != nil {
		t.Fatalf("compact snapshot failed: %v", err)
	}
	if snap.LastIncludedIndex != 8 || c.Node("n1").LogLen() != 2 {
		t.Fatalf("unexpected log state after compaction: snap=%d logLen=%d", snap.LastIncludedIndex, c.Node("n1").LogLen())
	}

	// Восстанавливаем сеть: n3 догоняет через InstallSnapshot + хвост журнала
	c.Heal()
	c.Replicate("n1")

	for i := 1; i <= 10; i++ {
		v, ok := c.Node("n3").LocalGet(fmt.Sprintf("k%d", i))
		if !ok || v != fmt.Sprintf("v%d", i) {
			t.Fatalf("n3 missing key k%d after snapshot catchup: got %q (%v)", i, v, ok)
		}
	}
}
