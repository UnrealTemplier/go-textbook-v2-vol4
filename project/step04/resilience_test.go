package step04

import (
	"context"
	"errors"
	"math/rand/v2"
	"sync"
	"sync/atomic"
	"testing"
	"time"
)

func TestCircuitBreakerTransitionsAndHalfOpenQuota(t *testing.T) {
	t.Parallel()
	now := time.Unix(1_700_000_000, 0)
	cb := NewCircuitBreaker(2, 1, 5*time.Second, func() time.Time { return now })

	boom := errors.New("upstream 503")
	_ = cb.Execute(func() error { return boom })
	_ = cb.Execute(func() error { return boom })
	if cb.State() != StateOpen {
		t.Fatalf("expected StateOpen, got %v", cb.State())
	}
	if err := cb.Execute(func() error { return nil }); !errors.Is(err, ErrOpenState) {
		t.Fatalf("expected ErrOpenState, got %v", err)
	}

	// Переходим в Half-Open: 1 запрос пускает, 2-й параллельный отбивает ErrTooManyRequests.
	now = now.Add(6 * time.Second)
	entered := make(chan struct{})
	release := make(chan struct{})
	var wg sync.WaitGroup
	wg.Add(1)
	go func() {
		defer wg.Done()
		_ = cb.Execute(func() error {
			close(entered)
			<-release
			return nil
		})
	}()

	<-entered
	if err := cb.Execute(func() error { return nil }); !errors.Is(err, ErrTooManyRequests) {
		t.Fatalf("expected ErrTooManyRequests while half-open probe in flight, got %v", err)
	}
	close(release)
	wg.Wait()

	if cb.State() != StateClosed {
		t.Fatalf("expected StateClosed after successful probe, got %v", cb.State())
	}
}

func TestRetryStopsOnPermanentError(t *testing.T) {
	t.Parallel()
	calls := 0
	p := RetryPolicy{
		MaxAttempts: 5,
		BaseDelay:   time.Millisecond,
		MaxDelay:    5 * time.Millisecond,
		JitterRNG:   rand.New(rand.NewPCG(1, 2)),
	}
	err := Retry(context.Background(), p, func(context.Context) error {
		calls++
		return PermanentError{Err: errors.New("400 bad request")}
	})
	if err == nil || calls != 1 {
		t.Fatalf("expected immediate stop on permanent error after 1 call, got calls=%d err=%v", calls, err)
	}
}

func TestSingleflightCoalescesConcurrentCalls(t *testing.T) {
	t.Parallel()
	var sf Singleflight[string]
	var execCount atomic.Int32
	gate := make(chan struct{})

	var wg sync.WaitGroup
	for range 25 {
		wg.Add(1)
		go func() {
			defer wg.Done()
			v, err, _ := sf.Do("hot-key", func() (string, error) {
				execCount.Add(1)
				<-gate
				return "cached-val", nil
			})
			if err != nil || v != "cached-val" {
				t.Errorf("unexpected result: v=%q err=%v", v, err)
			}
		}()
	}

	time.Sleep(15 * time.Millisecond)
	close(gate)
	wg.Wait()

	if got := execCount.Load(); got != 1 {
		t.Fatalf("expected 1 backend execution, got %d", got)
	}
}

func TestClientIPAndHotConfig(t *testing.T) {
	t.Parallel()
	if got := ClientIP("10.0.0.5:54321"); got != "10.0.0.5" {
		t.Fatalf("expected 10.0.0.5, got %q", got)
	}
	if got := ClientIP("[2001:db8::1]:443"); got != "2001:db8::1" {
		t.Fatalf("expected IPv6 host, got %q", got)
	}

	type cfg struct{ TimeoutMS int }
	hc := NewHotConfig(&cfg{TimeoutMS: 200})
	hc.Update(&cfg{TimeoutMS: 500})
	if hc.Get().TimeoutMS != 500 {
		t.Fatalf("expected updated config 500, got %d", hc.Get().TimeoutMS)
	}
}
