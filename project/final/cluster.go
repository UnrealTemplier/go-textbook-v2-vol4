package final

import (
	"bytes"
	"context"
	"crypto/ed25519"
	"crypto/tls"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"log/slog"
	"net/http"
	"net/http/httptest"
	"strings"
	"sync"
	"time"

	"github.com/UnrealTemplier/go-textbook-v2-vol4/project/step02"
	"github.com/UnrealTemplier/go-textbook-v2-vol4/project/step04"
	"github.com/UnrealTemplier/go-textbook-v2-vol4/project/step05"
	"github.com/UnrealTemplier/go-textbook-v2-vol4/project/step06"
	"github.com/UnrealTemplier/go-textbook-v2-vol4/project/step07"
	"github.com/UnrealTemplier/go-textbook-v2-vol4/project/step08"
)

// RaftKVCluster объединяет движок Raft, mTLS, EdDSA JWT + RBAC/ABAC, AppSec-периметр,
// CircuitBreaker/Singleflight и стек Observability (Prometheus + OTel + slog).
type RaftKVCluster struct {
	mu       sync.RWMutex
	raft     *step02.Cluster
	leaderID string
	ca       *step05.Bundle
	jwtPub   ed25519.PublicKey
	jwtPriv  ed25519.PrivateKey
	hmacKey  []byte
	nonces   *step06.MemoryNonceStore
	metrics  *step07.MetricsRegistry
	probes   *step08.Probes
	breaker  *step04.CircuitBreaker
	sf       step04.Singleflight[string]
	logger   *slog.Logger
	asyncLog *step07.AsyncLogHandler
}

func NewRaftKVCluster(nodeIDs []string, logOut io.Writer) (*RaftKVCluster, error) {
	if logOut == nil {
		logOut = io.Discard
	}
	ca, err := step05.NewTestCA("RaftKV")
	if err != nil {
		return nil, err
	}
	pub, priv, err := ed25519.GenerateKey(nil)
	if err != nil {
		return nil, err
	}

	rc := step02.NewCluster(nodeIDs)
	if !rc.Elect(nodeIDs[0]) {
		return nil, errors.New("failed initial raft leader election")
	}

	asyncLog := step07.NewAsyncLogHandler(logOut, 256, 32)
	logger := slog.New(step07.NewTraceLogHandler(asyncLog)).With("service", "raftkv")

	reg := step07.NewMetricsRegistry("v1.0.0", nil)
	reg.RegisterGaugeFunc("raftkv_is_leader", func() float64 { return 1 })

	return &RaftKVCluster{
		raft:     rc,
		leaderID: nodeIDs[0],
		ca:       ca,
		jwtPub:   pub,
		jwtPriv:  priv,
		hmacKey:  []byte("raftkv-cluster-hmac-secret"),
		nonces:   step06.NewMemoryNonceStore(),
		metrics:  reg,
		probes:   step08.NewProbes(true),
		breaker:  step04.NewCircuitBreaker(5, 1, 2*time.Second, nil),
		logger:   logger,
		asyncLog: asyncLog,
	}, nil
}

func (c *RaftKVCluster) CA() *step05.Bundle      { return c.ca }
func (c *RaftKVCluster) Metrics() *step07.MetricsRegistry { return c.metrics }
func (c *RaftKVCluster) Probes() *step08.Probes  { return c.probes }

func (c *RaftKVCluster) IssueToken(sub, role, tenant string, ttl time.Duration) (string, error) {
	return step05.SignEdDSAJWT(c.jwtPriv, step05.RaftClaims{
		RegisteredClaims: step05.RegisteredClaims{
			Subject:   sub,
			ExpiresAt: time.Now().Add(ttl).Unix(),
		},
		Role:   role,
		Tenant: tenant,
	})
}

func (c *RaftKVCluster) PartitionLeaderAndElectNext(newLeaderID string) bool {
	c.mu.Lock()
	defer c.mu.Unlock()
	old := c.leaderID
	others := make([]string, 0, 2)
	for _, id := range []string{"n1", "n2", "n3"} {
		if id != old {
			others = append(others, id)
		}
	}
	c.raft.Partition([]string{old}, others)
	if !c.raft.Elect(newLeaderID) {
		return false
	}
	c.leaderID = newLeaderID
	return true
}

func (c *RaftKVCluster) Heal() { c.raft.Heal() }

func (c *RaftKVCluster) Handler() http.Handler {
	mux := http.NewServeMux()
	c.probes.Register(mux)
	mux.HandleFunc("GET /metrics", func(w http.ResponseWriter, _ *http.Request) {
		w.Header().Set("Content-Type", "text/plain; version=0.0.4")
		_, _ = io.WriteString(w, c.metrics.Exposition())
	})

	wrapKV := func(h http.Handler) http.Handler {
		return step06.SecurityHeadersMiddleware(
			step06.CORSMiddleware([]string{"https://console.raftkv.local"})(
				c.authMiddleware(h),
			),
		)
	}
	mux.Handle("PUT /kv/{key}", wrapKV(http.HandlerFunc(c.handlePut)))
	mux.Handle("GET /kv/{key}", wrapKV(http.HandlerFunc(c.handleGet)))

	return c.traceMiddleware(step07.MetricsMiddleware(c.metrics)(mux))
}

func (c *RaftKVCluster) traceMiddleware(next http.Handler) http.Handler {
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		ctx := r.Context()
		if tp := r.Header.Get("traceparent"); tp != "" {
			if sc, ok := step07.ParseTraceparent(tp); ok {
				ctx = step07.ContextWithSpanContext(ctx, sc)
			}
		}
		ctx, sp := step07.NewSpan(ctx, r.Method+" "+r.URL.Path)
		defer sp.End()
		w.Header().Set("traceparent", step07.FormatTraceparent(sp.Ctx))
		next.ServeHTTP(w, r.WithContext(ctx))
	})
}

type claimsCtxKey struct{}

func (c *RaftKVCluster) authMiddleware(next http.Handler) http.Handler {
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		hdr := r.Header.Get("Authorization")
		if !strings.HasPrefix(hdr, "Bearer ") {
			http.Error(w, "missing bearer token", http.StatusUnauthorized)
			return
		}
		claims, err := step05.VerifyEdDSAJWT(c.jwtPub, strings.TrimPrefix(hdr, "Bearer "), time.Now())
		if err != nil {
			http.Error(w, "invalid token", http.StatusUnauthorized)
			return
		}
		ctx := context.WithValue(r.Context(), claimsCtxKey{}, claims)
		next.ServeHTTP(w, r.WithContext(ctx))
	})
}

func (c *RaftKVCluster) handlePut(w http.ResponseWriter, r *http.Request) {
	key := r.PathValue("key")
	claims, _ := r.Context().Value(claimsCtxKey{}).(step05.RaftClaims)
	if err := step05.AuthorizeKV(claims, "write", key); err != nil {
		http.Error(w, "forbidden", http.StatusForbidden)
		return
	}

	var body struct {
		Value string `json:"value"`
	}
	if err := json.NewDecoder(http.MaxBytesReader(w, r.Body, 4096)).Decode(&body); err != nil {
		http.Error(w, "invalid json", http.StatusBadRequest)
		return
	}

	err := c.breaker.Execute(func() error {
		c.mu.RLock()
		leader := c.leaderID
		c.mu.RUnlock()
		return c.raft.Put(leader, key, body.Value)
	})
	if err != nil {
		c.logger.ErrorContext(r.Context(), "raft put failed", "key", key, "err", err)
		http.Error(w, err.Error(), http.StatusServiceUnavailable)
		return
	}
	c.logger.InfoContext(r.Context(), "raft put committed", "key", key, "subject", claims.Subject)
	w.WriteHeader(http.StatusCreated)
}

func (c *RaftKVCluster) handleGet(w http.ResponseWriter, r *http.Request) {
	key := r.PathValue("key")
	claims, _ := r.Context().Value(claimsCtxKey{}).(step05.RaftClaims)
	if err := step05.AuthorizeKV(claims, "read", key); err != nil {
		http.Error(w, "forbidden", http.StatusForbidden)
		return
	}

	val, err, _ := c.sf.Do("get:"+key, func() (string, error) {
		c.mu.RLock()
		leader := c.leaderID
		c.mu.RUnlock()
		return c.raft.ReadIndex(leader, key)
	})
	if errors.Is(err, step02.ErrKeyNotFound) {
		http.Error(w, "not found", http.StatusNotFound)
		return
	}
	if err != nil {
		http.Error(w, err.Error(), http.StatusServiceUnavailable)
		return
	}
	w.Header().Set("Content-Type", "application/json")
	_ = json.NewEncoder(w).Encode(map[string]string{"key": key, "value": val})
}

func (c *RaftKVCluster) StartMTLSServer(allowedSPIFFE []string) (*httptest.Server, *tls.Config, error) {
	srvCert, err := c.ca.IssueServiceCert("spiffe://raftkv.local/ns/prod/sa/raft-node", []string{"127.0.0.1", "localhost"})
	if err != nil {
		return nil, nil, err
	}
	cliCert, err := c.ca.IssueServiceCert(allowedSPIFFE[0], nil)
	if err != nil {
		return nil, nil, err
	}
	ts := httptest.NewUnstartedServer(c.Handler())
	ts.TLS = c.ca.ServerTLSConfig(srvCert, allowedSPIFFE)
	ts.StartTLS()
	return ts, c.ca.ClientTLSConfig(cliCert, "localhost"), nil
}

func (c *RaftKVCluster) Shutdown() {
	_ = step08.GracefulShutdown(context.Background(), c.probes, nil, c.asyncLog.Shutdown)
}

// PutJSON выполняет авторизованный PUT-запрос через mTLS-клиент.
func PutJSON(client *http.Client, baseURL, token, key, value string) (int, error) {
	payload, _ := json.Marshal(map[string]string{"value": value})
	req, err := http.NewRequest(http.MethodPut, fmt.Sprintf("%s/kv/%s", baseURL, key), bytes.NewReader(payload))
	if err != nil {
		return 0, err
	}
	req.Header.Set("Authorization", "Bearer "+token)
	req.Header.Set("Content-Type", "application/json")
	resp, err := client.Do(req)
	if err != nil {
		return 0, err
	}
	defer resp.Body.Close()
	_, _ = io.Copy(io.Discard, resp.Body)
	return resp.StatusCode, nil
}
