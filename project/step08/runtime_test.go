package step08

import (
	"context"
	"net/http"
	"net/http/httptest"
	"net/url"
	"os"
	"path/filepath"
	"testing"
	"time"
)

func TestProbesAndGracefulShutdown(t *testing.T) {
	t.Parallel()
	probes := NewProbes(true)
	mux := http.NewServeMux()
	probes.Register(mux)

	rec := httptest.NewRecorder()
	mux.ServeHTTP(rec, httptest.NewRequest(http.MethodGet, "/readyz", nil))
	if rec.Code != http.StatusOK {
		t.Fatalf("expected 200 when ready, got %d", rec.Code)
	}

	hookCalled := false
	srv := &http.Server{Handler: mux}
	if err := GracefulShutdown(context.Background(), probes, srv, func() { hookCalled = true }); err != nil {
		t.Fatalf("unexpected shutdown err: %v", err)
	}
	if probes.IsReady() || !hookCalled {
		t.Fatal("expected probes not ready and cleanup hook called")
	}

	recDown := httptest.NewRecorder()
	mux.ServeHTTP(recDown, httptest.NewRequest(http.MethodGet, "/readyz", nil))
	if recDown.Code != http.StatusServiceUnavailable {
		t.Fatalf("expected 503 after shutdown start, got %d", recDown.Code)
	}
}

func TestConfigMapSymlinkDataSwapReload(t *testing.T) {
	t.Parallel()
	dir := t.TempDir()
	v1Dir := filepath.Join(dir, "..data_v1")
	v2Dir := filepath.Join(dir, "..data_v2")
	_ = os.MkdirAll(v1Dir, 0o755)
	_ = os.MkdirAll(v2Dir, 0o755)
	_ = os.WriteFile(filepath.Join(v1Dir, "config.json"), []byte(`{"max_batch_size":32}`), 0o600)
	_ = os.WriteFile(filepath.Join(v2Dir, "config.json"), []byte(`{"max_batch_size":128}`), 0o600)

	dataLink := filepath.Join(dir, "..data")
	if err := os.Symlink("..data_v1", dataLink); err != nil {
		t.Skipf("symlink unsupported: %v", err)
	}
	if err := os.Symlink(filepath.Join("..data", "config.json"), filepath.Join(dir, "config.json")); err != nil {
		t.Fatal(err)
	}

	reloader, err := NewConfigMapReloader(dir, "config.json")
	if err != nil {
		t.Fatal(err)
	}
	if reloader.Get().MaxBatchSize != 32 {
		t.Fatalf("expected initial batch size 32, got %d", reloader.Get().MaxBatchSize)
	}

	// Имитируем атомарный своп ..data в Kubelet
	tmpLink := filepath.Join(dir, "..data_tmp")
	_ = os.Symlink("..data_v2", tmpLink)
	if err := os.Rename(tmpLink, dataLink); err != nil {
		t.Fatal(err)
	}
	if err := reloader.Reload(); err != nil {
		t.Fatal(err)
	}
	if reloader.Get().MaxBatchSize != 128 {
		t.Fatalf("expected reloaded batch size 128, got %d", reloader.Get().MaxBatchSize)
	}
}

func TestSafeReverseProxyRewrite(t *testing.T) {
	t.Parallel()
	backend := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if r.URL.Path != "/api/kv/item" {
			t.Fatalf("unexpected backend path %q", r.URL.Path)
		}
		if r.Header.Get("X-Internal-Debug") != "" {
			t.Fatal("internal header must be stripped")
		}
		_, _ = w.Write([]byte("proxied:" + r.Host))
	}))
	defer backend.Close()

	u, _ := url.Parse(backend.URL + "/api")
	proxy := NewSafeReverseProxy(u)

	req := httptest.NewRequest(http.MethodGet, "/kv/item", nil)
	req.Header.Set("X-Internal-Debug", "1")
	rec := httptest.NewRecorder()
	proxy.ServeHTTP(rec, req)
	if rec.Code != http.StatusOK || rec.Body.String() != "proxied:"+u.Host {
		t.Fatalf("unexpected proxy response: %d %q (ctx=%v)", rec.Code, rec.Body.String(), time.Second)
	}
}
