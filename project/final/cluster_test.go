package final

import (
	"bytes"
	"encoding/json"
	"io"
	"net/http"
	"strings"
	"testing"
	"time"
)

func TestRaftKVEndToEndMTLSFailoverAndObservability(t *testing.T) {
	t.Parallel()
	var logBuf bytes.Buffer
	cluster, err := NewRaftKVCluster([]string{"n1", "n2", "n3"}, &logBuf)
	if err != nil {
		t.Fatalf("NewRaftKVCluster: %v", err)
	}

	ts, clientTLS, err := cluster.StartMTLSServer([]string{"spiffe://raftkv.local/ns/prod/sa/gateway"})
	if err != nil {
		t.Fatalf("StartMTLSServer: %v", err)
	}
	defer ts.Close()

	httpClient := &http.Client{
		Timeout:   3 * time.Second,
		Transport: &http.Transport{TLSClientConfig: clientTLS},
	}

	tok, err := cluster.IssueToken("svc-billing", "writer", "acme", 5*time.Minute)
	if err != nil {
		t.Fatal(err)
	}

	// 1. Запись в разрешённый тенант через mTLS + JWT
	code, err := PutJSON(httpClient, ts.URL, tok, "acme:rate", "99")
	if err != nil || code != http.StatusCreated {
		t.Fatalf("expected 201 Created, got code=%d err=%v", code, err)
	}

	// 2. Попытка записи в чужой тенант отбивается ABAC (403 Forbidden)
	code, err = PutJSON(httpClient, ts.URL, tok, "beta:rate", "1")
	if err != nil || code != http.StatusForbidden {
		t.Fatalf("expected 403 Forbidden for cross-tenant write, got code=%d err=%v", code, err)
	}

	// 3. Симулируем отказ лидера n1, выборы n2 в большинстве и чтение через ReadIndex
	if !cluster.PartitionLeaderAndElectNext("n2") {
		t.Fatal("failed failover election to n2")
	}

	req, _ := http.NewRequest(http.MethodGet, ts.URL+"/kv/acme:rate", nil)
	req.Header.Set("Authorization", "Bearer "+tok)
	resp, err := httpClient.Do(req)
	if err != nil {
		t.Fatalf("GET after failover failed: %v", err)
	}
	defer resp.Body.Close()
	if resp.StatusCode != http.StatusOK {
		t.Fatalf("expected 200 after failover, got %d", resp.StatusCode)
	}
	var got struct {
		Value string `json:"value"`
	}
	_ = json.NewDecoder(resp.Body).Decode(&got)
	if got.Value != "99" {
		t.Fatalf("expected value 99, got %q", got.Value)
	}
	if resp.Header.Get("traceparent") == "" {
		t.Fatal("expected traceparent response header")
	}

	// 4. Проверка метрик Prometheus (с нормализованным r.Pattern)
	mResp, err := httpClient.Get(ts.URL + "/metrics")
	if err != nil {
		t.Fatal(err)
	}
	mBody, _ := io.ReadAll(mResp.Body)
	_ = mResp.Body.Close()
	if !strings.Contains(string(mBody), `pattern="PUT /kv/{key}"`) || strings.Contains(string(mBody), "acme:rate") {
		t.Fatalf("unexpected metrics exposition:\n%s", mBody)
	}

	// 5. Graceful Shutdown с дренажем AsyncLogHandler
	cluster.Shutdown()
	if !strings.Contains(logBuf.String(), "raft put committed") || !strings.Contains(logBuf.String(), "trace_id") {
		t.Fatalf("expected drained structured logs with trace_id, got:\n%s", logBuf.String())
	}
}
