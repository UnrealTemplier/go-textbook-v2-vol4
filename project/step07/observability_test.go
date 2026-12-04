package step07

import (
	"bytes"
	"context"
	"errors"
	"fmt"
	"log/slog"
	"math"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"
)

func TestMetricsMiddlewareUsesNormalizedPatternAndPreservesFlusher(t *testing.T) {
	t.Parallel()
	reg := NewMetricsRegistry("v0.7.0", nil)
	mux := http.NewServeMux()
	mux.HandleFunc("GET /kv/{key}", func(w http.ResponseWriter, r *http.Request) {
		// Проверяем, что обёртка не сломала http.ResponseController.Flush()
		if err := http.NewResponseController(w).Flush(); err != nil {
			t.Fatalf("ResponseController.Flush failed: %v", err)
		}
		_, _ = w.Write([]byte(r.PathValue("key")))
	})

	srv := MetricsMiddleware(reg)(mux)
	for _, path := range []string{"/kv/user-1", "/kv/user-2", "/kv/user-3"} {
		rec := httptest.NewRecorder()
		srv.ServeHTTP(rec, httptest.NewRequest(http.MethodGet, path, nil))
		if rec.Code != http.StatusOK {
			t.Fatalf("unexpected code %d", rec.Code)
		}
	}

	out := reg.Exposition()
	if strings.Contains(out, "user-1") || !strings.Contains(out, `pattern="GET /kv/{key}"`) {
		t.Fatalf("expected normalized r.Pattern label without raw URL path, got:\n%s", out)
	}
}

func TestBurnRateMath(t *testing.T) {
	t.Parallel()
	// При SLO 99.9% (budget = 0.001) Burn Rate 14.4 соответствует 1.44% ошибок и 2%/час за 720ч месяц.
	br := BurnRate(0.0144, 0.999)
	if math.Abs(br-14.4) > 1e-9 {
		t.Fatalf("expected burn rate 14.4, got %v", br)
	}
	pct := BudgetBurnPercentPerHour(br, 720)
	if math.Abs(pct-2.0) > 1e-9 {
		t.Fatalf("expected 2%% budget burn per hour at BR=14.4, got %v", pct)
	}
}

func TestTraceLogHandlerWithAttrsAndAsyncDrain(t *testing.T) {
	t.Parallel()
	var buf bytes.Buffer
	async := NewAsyncLogHandler(&buf, 128, 32)
	logger := slog.New(NewTraceLogHandler(async)).With("service", "raftkv")

	ctx, sp := NewSpan(context.Background(), "kv.put")
	sp.Attrs["http.request.method"] = "PUT"
	sp.RecordError(errors.New("quorum timeout"))
	sp.SetStatusError("quorum timeout")
	sp.End()

	ctx = ContextWithBaggage(ctx, NewBaggage(nil).With("tenant", "acme"))
	if v, ok := BaggageFromContext(ctx).Member("tenant"); !ok || v != "acme" {
		t.Fatalf("unexpected baggage value: %q (%v)", v, ok)
	}

	tp := FormatTraceparent(sp.Ctx)
	parsed, ok := ParseTraceparent(tp)
	if !ok || parsed.TraceID != sp.Ctx.TraceID {
		t.Fatalf("failed traceparent roundtrip: %q", tp)
	}

	for i := range 25 {
		logger.InfoContext(ctx, fmt.Sprintf("entry-%d", i))
	}
	async.Shutdown()

	lines := strings.Split(strings.TrimSpace(buf.String()), "\n")
	if len(lines) != 25 {
		t.Fatalf("expected all 25 buffered log records drained on Shutdown, got %d", len(lines))
	}
	if !strings.Contains(lines[0], `"service":"raftkv"`) || !strings.Contains(lines[0], sp.Ctx.TraceID) {
		t.Fatalf("expected WithAttrs and trace_id preserved: %s", lines[0])
	}
}
