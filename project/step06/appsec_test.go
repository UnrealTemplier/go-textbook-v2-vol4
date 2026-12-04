package step06

import (
	"bytes"
	"crypto/hmac"
	"crypto/sha256"
	"encoding/hex"
	"io"
	"log/slog"
	"net"
	"net/http"
	"net/http/httptest"
	"os"
	"path/filepath"
	"slices"
	"strings"
	"testing"
	"time"
)

func TestIsBlockedIPHandlesPublicAndMappedIPv4WithoutRecursion(t *testing.T) {
	t.Parallel()
	if IsBlockedIP(net.ParseIP("8.8.8.8")) {
		t.Fatal("8.8.8.8 must not be blocked")
	}
	if !IsBlockedIP(net.ParseIP("::ffff:127.0.0.1")) {
		t.Fatal("IPv4-mapped loopback must be blocked")
	}
	if !IsBlockedIP(net.ParseIP("169.254.169.254")) {
		t.Fatal("cloud metadata IP must be blocked")
	}
}

func TestSafeSnapshotHandlerBlocksSymlinkEscapeWithOSRoot(t *testing.T) {
	t.Parallel()
	dir := t.TempDir()
	outside := t.TempDir()
	secretPath := filepath.Join(outside, "secret.txt")
	if err := os.WriteFile(secretPath, []byte("top-secret"), 0o600); err != nil {
		t.Fatal(err)
	}
	snapDir := filepath.Join(dir, "snaps")
	if err := os.MkdirAll(snapDir, 0o755); err != nil {
		t.Fatal(err)
	}
	if err := os.WriteFile(filepath.Join(snapDir, "snap-01.json"), []byte(`{"idx":1}`), 0o600); err != nil {
		t.Fatal(err)
	}
	// Симлинк на внешний файл — os.OpenRoot обязан его заблокировать!
	if err := os.Symlink(secretPath, filepath.Join(snapDir, "escape.txt")); err != nil {
		t.Skipf("symlink creation skipped: %v", err)
	}

	root, err := os.OpenRoot(snapDir)
	if err != nil {
		t.Fatal(err)
	}
	defer root.Close()

	mux := http.NewServeMux()
	mux.Handle("GET /snapshots/{file}", SafeSnapshotHandler(root))

	recOK := httptest.NewRecorder()
	mux.ServeHTTP(recOK, httptest.NewRequest(http.MethodGet, "/snapshots/snap-01.json", nil))
	if recOK.Code != http.StatusOK {
		t.Fatalf("expected 200 for valid snapshot, got %d", recOK.Code)
	}

	recEsc := httptest.NewRecorder()
	mux.ServeHTTP(recEsc, httptest.NewRequest(http.MethodGet, "/snapshots/escape.txt", nil))
	if recEsc.Code != http.StatusNotFound {
		t.Fatalf("expected 404 for symlink escape, got %d", recEsc.Code)
	}
}

func TestAntiReplayVerifiesSignatureBeforeClaimingNonce(t *testing.T) {
	t.Parallel()
	secret := []byte("cluster-hmac-key")
	store := NewMemoryNonceStore()
	now := time.Unix(1_700_000_000, 0)

	h := AntiReplayMiddleware(secret, time.Minute, store, func() time.Time { return now })(
		http.HandlerFunc(func(w http.ResponseWriter, _ *http.Request) {
			w.WriteHeader(http.StatusOK)
		}),
	)

	// 1. Злоумышленник пытается «сжечь» nonce "n-1" неверной подписью.
	badReq := httptest.NewRequest(http.MethodPost, "/kv", nil)
	badReq.Header.Set("X-Timestamp", "1700000000")
	badReq.Header.Set("X-Nonce", "n-1")
	badReq.Header.Set("X-Signature", strings.Repeat("00", 32))
	badRec := httptest.NewRecorder()
	h.ServeHTTP(badRec, badReq)
	if badRec.Code != http.StatusUnauthorized {
		t.Fatalf("expected 401 on invalid HMAC, got %d", badRec.Code)
	}

	// 2. Легитимный запрос с тем же nonce "n-1" и верной hex-подписью обязан пройти!
	mac := hmac.New(sha256.New, secret)
	mac.Write([]byte("1700000000.n-1"))
	sigHex := hex.EncodeToString(mac.Sum(nil))

	goodReq := httptest.NewRequest(http.MethodPost, "/kv", nil)
	goodReq.Header.Set("X-Timestamp", "1700000000")
	goodReq.Header.Set("X-Nonce", "n-1")
	goodReq.Header.Set("X-Signature", sigHex)
	goodRec := httptest.NewRecorder()
	h.ServeHTTP(goodRec, goodReq)
	if goodRec.Code != http.StatusOK {
		t.Fatalf("expected 200 on first valid request, got %d (%s)", goodRec.Code, goodRec.Body.String())
	}

	// 3. Повтор валидного запроса должен отбиться как 409 Conflict.
	replayRec := httptest.NewRecorder()
	h.ServeHTTP(replayRec, goodReq.Clone(goodReq.Context()))
	if replayRec.Code != http.StatusConflict {
		t.Fatalf("expected 409 on replay, got %d", replayRec.Code)
	}
}

func TestCORSVaryOriginAndLogRedaction(t *testing.T) {
	t.Parallel()
	h := CORSMiddleware([]string{"https://console.raftkv.local"})(
		http.HandlerFunc(func(w http.ResponseWriter, _ *http.Request) {
			w.WriteHeader(http.StatusOK)
		}),
	)
	req := httptest.NewRequest(http.MethodGet, "/kv", nil)
	req.Header.Set("Origin", "https://console.raftkv.local")
	rec := httptest.NewRecorder()
	h.ServeHTTP(rec, req)

	if !slices.Contains(rec.Header().Values("Vary"), "Origin") {
		t.Fatalf("expected Vary: Origin header, got %v", rec.Header().Values("Vary"))
	}

	var buf bytes.Buffer
	logger := slog.New(slog.NewJSONHandler(&buf, &slog.HandlerOptions{
		ReplaceAttr: RedactAttr("password", "token"),
	}))
	logger.Info("auth", "secret", SecretString("top-secret-1"), "password", "raw-pass-2")
	out, _ := io.ReadAll(&buf)
	if strings.Contains(string(out), "top-secret-1") || strings.Contains(string(out), "raw-pass-2") {
		t.Fatalf("secrets leaked in logs: %s", out)
	}
}
