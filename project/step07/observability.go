package step07

import (
	"context"
	"crypto/rand"
	"encoding/hex"
	"fmt"
	"io"
	"log/slog"
	"maps"
	"net/http"
	"slices"
	"strings"
	"sync"
	"sync/atomic"
	"time"
)

// --- 1. Метрики Prometheus-формата и нормализация маршрута r.Pattern ---

type MetricsRegistry struct {
	mu        sync.RWMutex
	counters  map[string]*atomic.Uint64
	gauges    map[string]func() float64
	buckets   []float64
	histCount map[string]uint64
	histSum   map[string]float64
	histBins  map[string][]uint64
	buildInfo string
}

func NewMetricsRegistry(serviceVersion string, buckets []float64) *MetricsRegistry {
	if len(buckets) == 0 {
		buckets = []float64{0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0}
	}
	return &MetricsRegistry{
		counters:  make(map[string]*atomic.Uint64),
		gauges:    make(map[string]func() float64),
		buckets:   slices.Clone(buckets),
		histCount: make(map[string]uint64),
		histSum:   make(map[string]float64),
		histBins:  make(map[string][]uint64),
		buildInfo: serviceVersion,
	}
}

func (m *MetricsRegistry) IncRequest(method, pattern string, status int) {
	key := fmt.Sprintf(`method=%q,pattern=%q,status="%d"`, method, pattern, status)
	m.mu.RLock()
	c, ok := m.counters[key]
	m.mu.RUnlock()
	if !ok {
		m.mu.Lock()
		c, ok = m.counters[key]
		if !ok {
			c = &atomic.Uint64{}
			m.counters[key] = c
		}
		m.mu.Unlock()
	}
	c.Add(1)
}

func (m *MetricsRegistry) ObserveDuration(pattern string, sec float64) {
	m.mu.Lock()
	defer m.mu.Unlock()
	bins, ok := m.histBins[pattern]
	if !ok {
		bins = make([]uint64, len(m.buckets))
		m.histBins[pattern] = bins
	}
	for i, b := range m.buckets {
		if sec <= b {
			bins[i]++
		}
	}
	m.histCount[pattern]++
	m.histSum[pattern] += sec
}

func (m *MetricsRegistry) RegisterGaugeFunc(name string, fn func() float64) {
	m.mu.Lock()
	defer m.mu.Unlock()
	m.gauges[name] = fn
}

func (m *MetricsRegistry) Exposition() string {
	var b strings.Builder
	fmt.Fprintf(&b, "# TYPE app_build_info gauge\napp_build_info{version=%q} 1\n", m.buildInfo)

	m.mu.RLock()
	defer m.mu.RUnlock()
	for name, fn := range m.gauges {
		fmt.Fprintf(&b, "# TYPE %s gauge\n%s %g\n", name, name, fn())
	}
	if len(m.counters) > 0 {
		b.WriteString("# TYPE http_requests_total counter\n")
		for k, v := range m.counters {
			fmt.Fprintf(&b, "http_requests_total{%s} %d\n", k, v.Load())
		}
	}
	if len(m.histCount) > 0 {
		b.WriteString("# TYPE http_request_duration_seconds histogram\n")
		for pat, cnt := range m.histCount {
			bins := m.histBins[pat]
			for i, upper := range m.buckets {
				fmt.Fprintf(&b, "http_request_duration_seconds_bucket{pattern=%q,le=\"%g\"} %d\n", pat, upper, bins[i])
			}
			fmt.Fprintf(&b, "http_request_duration_seconds_bucket{pattern=%q,le=\"+Inf\"} %d\n", pat, cnt)
			fmt.Fprintf(&b, "http_request_duration_seconds_sum{pattern=%q} %g\n", pat, m.histSum[pat])
			fmt.Fprintf(&b, "http_request_duration_seconds_count{pattern=%q} %d\n", pat, cnt)
		}
	}
	return b.String()
}

// StatusRecorder фиксирует только первый статус-код и реализует Unwrap() для http.Flusher/ResponseController.
type StatusRecorder struct {
	http.ResponseWriter
	statusCode  int
	wroteHeader bool
}

func (sr *StatusRecorder) WriteHeader(code int) {
	if !sr.wroteHeader {
		sr.statusCode = code
		sr.wroteHeader = true
	}
	sr.ResponseWriter.WriteHeader(code)
}

func (sr *StatusRecorder) Write(p []byte) (int, error) {
	if !sr.wroteHeader {
		sr.statusCode = http.StatusOK
		sr.wroteHeader = true
	}
	return sr.ResponseWriter.Write(p)
}

// Unwrap позволяет http.ResponseController и http.Flusher добираться до базового ResponseWriter.
func (sr *StatusRecorder) Unwrap() http.ResponseWriter {
	return sr.ResponseWriter
}

// MetricsMiddleware использует нормализованный шаблон r.Pattern (Go 1.22+), защищая TSDB от взрыва кардинальности.
func MetricsMiddleware(reg *MetricsRegistry) func(http.Handler) http.Handler {
	return func(next http.Handler) http.Handler {
		return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
			start := time.Now()
			rec := &StatusRecorder{ResponseWriter: w, statusCode: http.StatusOK}
			next.ServeHTTP(rec, r)

			pat := r.Pattern
			if pat == "" {
				pat = "unmatched"
			}
			reg.IncRequest(r.Method, pat, rec.statusCode)
			reg.ObserveDuration(pat, time.Since(start).Seconds())
		})
	}
}

// --- 2. Точная математика SLO и Burn Rate ---

// BurnRate вычисляет скорость выжигания бюджета ошибок.
// Для месячного SLO 99.9% (бюджет 0.001, 720 часов) Burn Rate = 14.4 означает расход ровно 2% бюджета в час.
func BurnRate(errorRatio, sloTarget float64) float64 {
	errorBudget := 1.0 - sloTarget
	if errorBudget <= 0 {
		return 0
	}
	return errorRatio / errorBudget
}

func BudgetBurnPercentPerHour(burnRate float64, windowHours float64) float64 {
	if windowHours <= 0 {
		return 0
	}
	return (burnRate / windowHours) * 100.0
}

// --- 3. Трассировка W3C traceparent, иммутабельный Baggage и Span Links ---

type SpanContext struct {
	TraceID string
	SpanID  string
	Sampled bool
}

func (sc SpanContext) IsValid() bool {
	return len(sc.TraceID) == 32 && len(sc.SpanID) == 16
}

type Span struct {
	Name      string
	Ctx       SpanContext
	ParentID  string
	Attrs     map[string]string // SemConv v1.26+: http.request.method, http.response.status_code, server.address
	Links     []SpanContext
	ErrMsg    string
	StatusErr bool
	StartTime time.Time
	EndTime   time.Time
}

func (s *Span) RecordError(err error) {
	if err != nil {
		s.ErrMsg = err.Error()
	}
}

// SetStatus явно переводит спан в статус ошибки (одного RecordError недостаточно в Jaeger/Tempo).
func (s *Span) SetStatusError(desc string) {
	s.StatusErr = true
	s.ErrMsg = desc
}

func (s *Span) End() { s.EndTime = time.Now() }

type spanCtxKey struct{}

func ContextWithSpanContext(ctx context.Context, sc SpanContext) context.Context {
	return context.WithValue(ctx, spanCtxKey{}, sc)
}

func SpanContextFromContext(ctx context.Context) SpanContext {
	sc, _ := ctx.Value(spanCtxKey{}).(SpanContext)
	return sc
}

func NewSpan(ctx context.Context, name string, links ...SpanContext) (context.Context, *Span) {
	parent := SpanContextFromContext(ctx)
	traceID := parent.TraceID
	if len(traceID) != 32 {
		var b [16]byte
		_, _ = rand.Read(b[:])
		traceID = hex.EncodeToString(b[:])
	}
	var sb [8]byte
	_, _ = rand.Read(sb[:])
	sc := SpanContext{TraceID: traceID, SpanID: hex.EncodeToString(sb[:]), Sampled: true}
	sp := &Span{
		Name:      name,
		Ctx:       sc,
		ParentID:  parent.SpanID,
		Attrs:     make(map[string]string),
		Links:     slices.Clone(links),
		StartTime: time.Now(),
	}
	return ContextWithSpanContext(ctx, sc), sp
}

func FormatTraceparent(sc SpanContext) string {
	flags := "00"
	if sc.Sampled {
		flags = "01"
	}
	return fmt.Sprintf("00-%s-%s-%s", sc.TraceID, sc.SpanID, flags)
}

func ParseTraceparent(header string) (SpanContext, bool) {
	parts := strings.Split(strings.TrimSpace(header), "-")
	if len(parts) != 4 || parts[0] != "00" || len(parts[1]) != 32 || len(parts[2]) != 16 {
		return SpanContext{}, false
	}
	return SpanContext{
		TraceID: parts[1],
		SpanID:  parts[2],
		Sampled: parts[3] == "01",
	}, true
}

// Baggage иммутабельно переносит бизнес-атрибуты по цепочке сервисов.
type Baggage struct {
	items map[string]string
}

type baggageKey struct{}

func NewBaggage(kv map[string]string) Baggage {
	return Baggage{items: maps.Clone(kv)}
}

func (b Baggage) With(k, v string) Baggage {
	next := maps.Clone(b.items)
	if next == nil {
		next = make(map[string]string)
	}
	next[k] = v
	return Baggage{items: next}
}

func (b Baggage) Member(k string) (string, bool) {
	v, ok := b.items[k]
	return v, ok
}

func ContextWithBaggage(ctx context.Context, b Baggage) context.Context {
	return context.WithValue(ctx, baggageKey{}, b)
}

func BaggageFromContext(ctx context.Context) Baggage {
	b, _ := ctx.Value(baggageKey{}).(Baggage)
	return b
}

// --- 4. Полноценный декоратор slog.Handler (4 метода) + AsyncLogHandler с дренажем ---

type TraceLogHandler struct {
	inner slog.Handler
}

func NewTraceLogHandler(inner slog.Handler) *TraceLogHandler {
	return &TraceLogHandler{inner: inner}
}

func (h *TraceLogHandler) Enabled(ctx context.Context, lvl slog.Level) bool {
	return h.inner.Enabled(ctx, lvl)
}

func (h *TraceLogHandler) Handle(ctx context.Context, r slog.Record) error {
	if sc := SpanContextFromContext(ctx); sc.IsValid() {
		r = r.Clone()
		r.AddAttrs(slog.String("trace_id", sc.TraceID), slog.String("span_id", sc.SpanID))
	}
	return h.inner.Handle(ctx, r)
}

func (h *TraceLogHandler) WithAttrs(attrs []slog.Attr) slog.Handler {
	return &TraceLogHandler{inner: h.inner.WithAttrs(attrs)}
}

func (h *TraceLogHandler) WithGroup(name string) slog.Handler {
	return &TraceLogHandler{inner: h.inner.WithGroup(name)}
}

type queuedLog struct {
	handler slog.Handler
	rec     slog.Record
}

// AsyncLogHandler буферизует логи и гарантированно сбрасывает очередь и пачку при Shutdown.
type AsyncLogHandler struct {
	inner     slog.Handler
	ch        chan queuedLog
	batchSize int
	wg        *sync.WaitGroup
	mu        *sync.RWMutex
	closed    *bool
}

func NewAsyncLogHandler(w io.Writer, queueSize, batchSize int) *AsyncLogHandler {
	inner := slog.NewJSONHandler(w, nil)
	closed := false
	h := &AsyncLogHandler{
		inner:     inner,
		ch:        make(chan queuedLog, max(1, queueSize)),
		batchSize: max(1, batchSize),
		wg:        &sync.WaitGroup{},
		mu:        &sync.RWMutex{},
		closed:    &closed,
	}
	h.wg.Add(1)
	go h.loop()
	return h
}

func (h *AsyncLogHandler) Enabled(ctx context.Context, lvl slog.Level) bool {
	return h.inner.Enabled(ctx, lvl)
}

func (h *AsyncLogHandler) Handle(_ context.Context, r slog.Record) error {
	h.mu.RLock()
	defer h.mu.RUnlock()
	if *h.closed {
		return nil
	}
	select {
	case h.ch <- queuedLog{handler: h.inner, rec: r.Clone()}:
		return nil
	default:
		return io.ErrShortWrite
	}
}

func (h *AsyncLogHandler) WithAttrs(attrs []slog.Attr) slog.Handler {
	return &AsyncLogHandler{
		inner:     h.inner.WithAttrs(attrs),
		ch:        h.ch,
		batchSize: h.batchSize,
		wg:        h.wg,
		mu:        h.mu,
		closed:    h.closed,
	}
}

func (h *AsyncLogHandler) WithGroup(name string) slog.Handler {
	return &AsyncLogHandler{
		inner:     h.inner.WithGroup(name),
		ch:        h.ch,
		batchSize: h.batchSize,
		wg:        h.wg,
		mu:        h.mu,
		closed:    h.closed,
	}
}

func (h *AsyncLogHandler) loop() {
	defer h.wg.Done()
	batch := make([]queuedLog, 0, h.batchSize)
	flush := func() {
		for _, item := range batch {
			_ = item.handler.Handle(context.Background(), item.rec)
		}
		batch = batch[:0]
	}

	ticker := time.NewTicker(25 * time.Millisecond)
	defer ticker.Stop()

	for {
		select {
		case item, ok := <-h.ch:
			if !ok {
				flush()
				return
			}
			batch = append(batch, item)
			if len(batch) >= h.batchSize {
				flush()
			}
		case <-ticker.C:
			if len(batch) > 0 {
				flush()
			}
		}
	}
}

func (h *AsyncLogHandler) Shutdown() {
	h.mu.Lock()
	if !*h.closed {
		*h.closed = true
		close(h.ch)
	}
	h.mu.Unlock()
	h.wg.Wait()
}
