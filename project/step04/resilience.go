package step04

import (
	"context"
	"errors"
	"math/rand/v2"
	"net"
	"sync"
	"sync/atomic"
	"time"
)

type CBState uint8

const (
	StateClosed CBState = iota
	StateOpen
	StateHalfOpen
)

var (
	// ErrOpenState возвращается предохранителем, когда цепь разомкнута.
	ErrOpenState = errors.New("breaker: circuit state is open")
	// ErrTooManyRequests возвращается в Half-Open при превышении квоты пробных запросов.
	ErrTooManyRequests = errors.New("breaker: too many requests in half-open state")
	// ErrBulkheadFull возвращается при исчерпании слотов изоляции.
	ErrBulkheadFull = errors.New("bulkhead: concurrency limit reached")
	// ErrLoadShed возвращается при сбросе избыточной нагрузки.
	ErrLoadShed = errors.New("shedder: overload shed")
)

type CircuitBreaker struct {
	mu           sync.Mutex
	state        CBState
	failures     int
	halfOpenUsed int
	maxFailures  int
	halfOpenMax  int
	openTimeout  time.Duration
	openedAt     time.Time
	now          func() time.Time
}

func NewCircuitBreaker(maxFailures, halfOpenMax int, openTimeout time.Duration, now func() time.Time) *CircuitBreaker {
	if now == nil {
		now = time.Now
	}
	return &CircuitBreaker{
		state:       StateClosed,
		maxFailures: max(1, maxFailures),
		halfOpenMax: max(1, halfOpenMax),
		openTimeout: openTimeout,
		now:         now,
	}
}

func (cb *CircuitBreaker) State() CBState {
	cb.mu.Lock()
	defer cb.mu.Unlock()
	return cb.state
}

func (cb *CircuitBreaker) Execute(fn func() error) error {
	cb.mu.Lock()
	switch cb.state {
	case StateOpen:
		if cb.now().Sub(cb.openedAt) >= cb.openTimeout {
			cb.state = StateHalfOpen
			cb.halfOpenUsed = 0
		} else {
			cb.mu.Unlock()
			return ErrOpenState
		}
	}
	if cb.state == StateHalfOpen {
		if cb.halfOpenUsed >= cb.halfOpenMax {
			cb.mu.Unlock()
			return ErrTooManyRequests
		}
		cb.halfOpenUsed++
	}
	cb.mu.Unlock()

	err := fn()

	cb.mu.Lock()
	defer cb.mu.Unlock()
	if err != nil {
		cb.failures++
		if cb.state == StateHalfOpen || cb.failures >= cb.maxFailures {
			cb.state = StateOpen
			cb.openedAt = cb.now()
		}
		return err
	}
	cb.failures = 0
	cb.state = StateClosed
	return nil
}

// PermanentError помечает ошибку, которую бессмысленно повторять (например, 400/401/404).
type PermanentError struct{ Err error }

func (e PermanentError) Error() string { return e.Err.Error() }
func (e PermanentError) Unwrap() error { return e.Err }

type TransientError struct{ Err error }

func (e TransientError) Error() string { return e.Err.Error() }
func (e TransientError) Unwrap() error { return e.Err }

// IsTransient проверяет только явно временные сбои (таймауты и TransientError),
// не используя устаревший netErr.Temporary() и не возвращая безусловный true.
func IsTransient(err error) bool {
	if err == nil {
		return false
	}
	var perm PermanentError
	if errors.As(err, &perm) {
		return false
	}
	var trans TransientError
	if errors.As(err, &trans) {
		return true
	}
	var netErr net.Error
	return errors.As(err, &netErr) && netErr.Timeout()
}

type RetryPolicy struct {
	MaxAttempts int
	BaseDelay   time.Duration
	MaxDelay    time.Duration
	JitterRNG   *rand.Rand
}

// ComputeBackoff рассчитывает задержку по алгоритму Full Jitter: random(0, min(cap, base * 2^attempt)).
func (p RetryPolicy) ComputeBackoff(attempt int) time.Duration {
	if attempt < 0 {
		attempt = 0
	}
	ceiling := p.BaseDelay
	for range attempt {
		if ceiling >= p.MaxDelay/2 {
			ceiling = p.MaxDelay
			break
		}
		ceiling *= 2
	}
	if ceiling > p.MaxDelay {
		ceiling = p.MaxDelay
	}
	if ceiling <= 0 {
		return 0
	}
	if p.JitterRNG != nil {
		return time.Duration(p.JitterRNG.Int64N(int64(ceiling) + 1))
	}
	return time.Duration(rand.Int64N(int64(ceiling) + 1))
}

func Retry(ctx context.Context, p RetryPolicy, fn func(context.Context) error) error {
	attempts := max(1, p.MaxAttempts)
	var lastErr error
	for attempt := range attempts {
		if err := ctx.Err(); err != nil {
			return err
		}
		lastErr = fn(ctx)
		if lastErr == nil || !IsTransient(lastErr) || attempt == attempts-1 {
			return lastErr
		}
		wait := p.ComputeBackoff(attempt)
		if wait > 0 {
			t := time.NewTimer(wait)
			select {
			case <-t.C:
			case <-ctx.Done():
				t.Stop()
				return ctx.Err()
			}
		}
	}
	return lastErr
}

// Singleflight схлопывает конкурентные вызовы с одинаковым ключом в одно исполнение.
type Singleflight[T any] struct {
	mu    sync.Mutex
	calls map[string]*sfCall[T]
}

type sfCall[T any] struct {
	done chan struct{}
	val  T
	err  error
}

func (g *Singleflight[T]) Do(key string, fn func() (T, error)) (val T, err error, shared bool) {
	g.mu.Lock()
	if g.calls == nil {
		g.calls = make(map[string]*sfCall[T])
	}
	if c, ok := g.calls[key]; ok {
		g.mu.Unlock()
		<-c.done
		return c.val, c.err, true
	}
	c := &sfCall[T]{done: make(chan struct{})}
	g.calls[key] = c
	g.mu.Unlock()

	c.val, c.err = fn()
	close(c.done)

	g.mu.Lock()
	delete(g.calls, key)
	g.mu.Unlock()

	return c.val, c.err, false
}

// Bulkhead ограничивает максимальное число одновременных выполнений для изоляции отсеков.
type Bulkhead struct {
	sem chan struct{}
}

func NewBulkhead(limit int) *Bulkhead {
	return &Bulkhead{sem: make(chan struct{}, max(1, limit))}
}

func (b *Bulkhead) Run(ctx context.Context, fn func() error) error {
	select {
	case b.sem <- struct{}{}:
		defer func() { <-b.sem }()
		return fn()
	case <-ctx.Done():
		return ErrBulkheadFull
	}
}

// LoadShedder сбрасывает избыточные запросы без ожидания, если число активных превышает порог.
type LoadShedder struct {
	maxInFlight int64
	inFlight    atomic.Int64
}

func NewLoadShedder(maxInFlight int64) *LoadShedder {
	return &LoadShedder{maxInFlight: max(1, maxInFlight)}
}

func (ls *LoadShedder) Allow(fn func() error) error {
	cur := ls.inFlight.Add(1)
	defer ls.inFlight.Add(-1)
	if cur > ls.maxInFlight {
		return ErrLoadShed
	}
	return fn()
}

// ClientIP безопасно выделяет IP без эфемерного порта для ключей Rate Limiter.
func ClientIP(remoteAddr string) string {
	host, _, err := net.SplitHostPort(remoteAddr)
	if err != nil {
		return remoteAddr
	}
	return host
}

// HotConfig обеспечивает lock-free чтение снимков конфигурации через atomic.Pointer[T].
type HotConfig[T any] struct {
	ptr atomic.Pointer[T]
}

func NewHotConfig[T any](initial *T) *HotConfig[T] {
	hc := &HotConfig[T]{}
	hc.ptr.Store(initial)
	return hc
}

func (hc *HotConfig[T]) Get() *T     { return hc.ptr.Load() }
func (hc *HotConfig[T]) Update(v *T) { hc.ptr.Store(v) }
