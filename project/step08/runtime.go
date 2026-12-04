package step08

import (
	"context"
	"encoding/json"
	"errors"
	"net/http"
	"net/http/httputil"
	"net/url"
	"os"
	"path/filepath"
	"sync/atomic"
	"time"
)

// Probes реализует раздельные /healthz и /readyz без каскадного пинга БД на каждый скрейп.
type Probes struct {
	ready atomic.Bool
}

func NewProbes(initialReady bool) *Probes {
	p := &Probes{}
	p.ready.Store(initialReady)
	return p
}

func (p *Probes) SetReady(v bool) { p.ready.Store(v) }
func (p *Probes) IsReady() bool   { return p.ready.Load() }

func (p *Probes) Register(mux *http.ServeMux) {
	mux.HandleFunc("GET /healthz", func(w http.ResponseWriter, _ *http.Request) {
		w.WriteHeader(http.StatusOK)
		_, _ = w.Write([]byte(`{"status":"alive"}`))
	})
	mux.HandleFunc("GET /readyz", func(w http.ResponseWriter, _ *http.Request) {
		if !p.ready.Load() {
			http.Error(w, `{"status":"draining"}`, http.StatusServiceUnavailable)
			return
		}
		w.WriteHeader(http.StatusOK)
		_, _ = w.Write([]byte(`{"status":"ready"}`))
	})
}

// NewSafeReverseProxy использует httputil.ReverseProxy.Rewrite (Go 1.20+) вместо устаревшего Director.
func NewSafeReverseProxy(target *url.URL) *httputil.ReverseProxy {
	return &httputil.ReverseProxy{
		Rewrite: func(pr *httputil.ProxyRequest) {
			pr.SetURL(target)
			pr.SetXForwarded()
			pr.Out.Host = target.Host
			// Скрываем внутренние отладочные заголовки при выходе к апстриму
			pr.Out.Header.Del("X-Internal-Debug")
		},
	}
}

// RuntimeConfig описывает конфигурацию, монтируемую через Kubernetes ConfigMap.
type RuntimeConfig struct {
	MaxBatchSize int           `json:"max_batch_size"`
	ReadTimeout  time.Duration `json:"read_timeout_ns"`
}

// ConfigMapReloader читает файл внутри каталога, учитывая атомарную подмену симлинка ..data в Kubelet.
type ConfigMapReloader struct {
	dir      string
	fileName string
	current  atomic.Pointer[RuntimeConfig]
}

func NewConfigMapReloader(dir, fileName string) (*ConfigMapReloader, error) {
	r := &ConfigMapReloader{dir: dir, fileName: fileName}
	if err := r.Reload(); err != nil {
		return nil, err
	}
	return r, nil
}

func (r *ConfigMapReloader) Reload() error {
	raw, err := os.ReadFile(filepath.Join(r.dir, r.fileName))
	if err != nil {
		return err
	}
	var cfg RuntimeConfig
	if err := json.Unmarshal(raw, &cfg); err != nil {
		return err
	}
	r.current.Store(&cfg)
	return nil
}

func (r *ConfigMapReloader) Get() *RuntimeConfig {
	return r.current.Load()
}

// GracefulShutdown переводит readyz в false, останавливает HTTP-сервер и вызывает дренажные хуки.
func GracefulShutdown(ctx context.Context, probes *Probes, srv *http.Server, hooks ...func()) error {
	if probes != nil {
		probes.SetReady(false)
	}
	var shutdownErr error
	if srv != nil {
		if err := srv.Shutdown(ctx); err != nil && !errors.Is(err, http.ErrServerClosed) {
			shutdownErr = err
		}
	}
	for _, fn := range hooks {
		if fn != nil {
			fn()
		}
	}
	return shutdownErr
}
