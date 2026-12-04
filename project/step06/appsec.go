package step06

import (
	"context"
	"crypto/hmac"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"io"
	"log/slog"
	"net"
	"net/http"
	"os"
	"slices"
	"strconv"
	"strings"
	"sync"
	"time"
)

var (
	ErrBlockedDestination = errors.New("appsec: destination IP is blocked")
	ErrReplayDetected     = errors.New("appsec: nonce already used")
	ErrInvalidSignature   = errors.New("appsec: invalid request signature")
)

// IsBlockedIP нормализует IPv4-mapped IPv6 адреса один раз в начале без бесконечной рекурсии.
func IsBlockedIP(ip net.IP) bool {
	if ip == nil {
		return true
	}
	if ip4 := ip.To4(); ip4 != nil {
		ip = ip4
	}
	return ip.IsLoopback() ||
		ip.IsPrivate() ||
		ip.IsLinkLocalUnicast() ||
		ip.IsLinkLocalMulticast() ||
		ip.IsMulticast() ||
		ip.IsUnspecified()
}

// NewSSRFProtectedClient возвращает HTTP-клиент, проверяющий IP прямо в DialContext (без TOCTOU DNS rebinding).
func NewSSRFProtectedClient(timeout time.Duration) *http.Client {
	dialer := &net.Dialer{Timeout: 3 * time.Second}
	tr := &http.Transport{
		DialContext: func(ctx context.Context, network, addr string) (net.Conn, error) {
			host, port, err := net.SplitHostPort(addr)
			if err != nil {
				return nil, err
			}
			ips, err := net.DefaultResolver.LookupIP(ctx, "ip", host)
			if err != nil {
				return nil, err
			}
			for _, ip := range ips {
				if IsBlockedIP(ip) {
					return nil, fmtErrBlocked(ip)
				}
			}
			if len(ips) == 0 {
				return nil, ErrBlockedDestination
			}
			return dialer.DialContext(ctx, network, net.JoinHostPort(ips[0].String(), port))
		},
	}
	return &http.Client{
		Timeout:   timeout,
		Transport: tr,
		CheckRedirect: func(_ *http.Request, _ []*http.Request) error {
			return http.ErrUseLastResponse
		},
	}
}

func fmtErrBlocked(ip net.IP) error {
	return errors.Join(ErrBlockedDestination, errors.New(ip.String()))
}

// SafeSnapshotHandler отдаёт файлы снапшотов строго внутри песочницы os.Root (Go 1.24),
// исключая Path Traversal и побег по символическим ссылкам на уровне дескрипторов ОС.
func SafeSnapshotHandler(root *os.Root) http.Handler {
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		name := strings.TrimPrefix(r.PathValue("file"), "/")
		if name == "" {
			http.Error(w, "missing file name", http.StatusBadRequest)
			return
		}
		f, err := root.Open(name)
		if err != nil {
			http.Error(w, "snapshot not found", http.StatusNotFound)
			return
		}
		defer f.Close()

		w.Header().Set("Content-Type", "application/octet-stream")
		_, _ = io.Copy(w, f)
	})
}

// NonceStore отслеживает использованные одноразовые ключи в окне защиты от replay-атак.
type NonceStore interface {
	Claim(ctx context.Context, nonce string, ttl time.Duration) (bool, error)
}

type MemoryNonceStore struct {
	mu   sync.Mutex
	seen map[string]time.Time
}

func NewMemoryNonceStore() *MemoryNonceStore {
	return &MemoryNonceStore{seen: make(map[string]time.Time)}
}

func (s *MemoryNonceStore) Claim(_ context.Context, nonce string, ttl time.Duration) (bool, error) {
	now := time.Now()
	s.mu.Lock()
	defer s.mu.Unlock()
	for k, exp := range s.seen {
		if now.After(exp) {
			delete(s.seen, k)
		}
	}
	if exp, ok := s.seen[nonce]; ok && now.Before(exp) {
		return false, nil
	}
	s.seen[nonce] = now.Add(ttl)
	return true, nil
}

// AntiReplayMiddleware сначала проверяет окно времени и HMAC-подпись (hex -> bytes),
// и только затем резервирует nonce, защищая хранилище от неаутентифицированного переполнения.
func AntiReplayMiddleware(secret []byte, window time.Duration, store NonceStore, nowFn func() time.Time) func(http.Handler) http.Handler {
	if nowFn == nil {
		nowFn = time.Now
	}
	return func(next http.Handler) http.Handler {
		return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
			tsRaw := r.Header.Get("X-Timestamp")
			nonce := r.Header.Get("X-Nonce")
			sigHex := r.Header.Get("X-Signature")
			if tsRaw == "" || nonce == "" || sigHex == "" {
				http.Error(w, "missing signature headers", http.StatusUnauthorized)
				return
			}
			tsSec, err := strconv.ParseInt(tsRaw, 10, 64)
			if err != nil {
				http.Error(w, "invalid timestamp", http.StatusUnauthorized)
				return
			}
			reqTime := time.Unix(tsSec, 0)
			diff := nowFn().Sub(reqTime)
			if diff < 0 {
				diff = -diff
			}
			if diff > window {
				http.Error(w, "timestamp outside window", http.StatusUnauthorized)
				return
			}

			sigBytes, err := hex.DecodeString(sigHex)
			if err != nil {
				http.Error(w, "malformed signature", http.StatusUnauthorized)
				return
			}
			mac := hmac.New(sha256.New, secret)
			mac.Write([]byte(tsRaw))
			mac.Write([]byte("."))
			mac.Write([]byte(nonce))
			expected := mac.Sum(nil)
			if !hmac.Equal(sigBytes, expected) {
				http.Error(w, ErrInvalidSignature.Error(), http.StatusUnauthorized)
				return
			}

			claimed, err := store.Claim(r.Context(), nonce, window)
			if err != nil {
				http.Error(w, "nonce store error", http.StatusServiceUnavailable)
				return
			}
			if !claimed {
				http.Error(w, ErrReplayDetected.Error(), http.StatusConflict)
				return
			}
			next.ServeHTTP(w, r)
		})
	}
}

// CORSMiddleware добавляет заголовок Vary: Origin при динамическом сопоставлении allowlist.
func CORSMiddleware(allowedOrigins []string) func(http.Handler) http.Handler {
	return func(next http.Handler) http.Handler {
		return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
			w.Header().Add("Vary", "Origin")
			origin := r.Header.Get("Origin")
			if origin != "" && slices.Contains(allowedOrigins, origin) {
				w.Header().Set("Access-Control-Allow-Origin", origin)
				w.Header().Set("Access-Control-Allow-Methods", "GET, PUT, DELETE, OPTIONS")
				w.Header().Set("Access-Control-Allow-Headers", "Authorization, Content-Type, X-Timestamp, X-Nonce, X-Signature")
			}
			if r.Method == http.MethodOptions {
				w.WriteHeader(http.StatusNoContent)
				return
			}
			next.ServeHTTP(w, r)
		})
	}
}

// SecurityHeadersMiddleware устанавливает базовые защитные HTTP-заголовки.
func SecurityHeadersMiddleware(next http.Handler) http.Handler {
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		w.Header().Set("X-Content-Type-Options", "nosniff")
		w.Header().Set("X-Frame-Options", "DENY")
		w.Header().Set("Cache-Control", "no-store")
		next.ServeHTTP(w, r)
	})
}

// SecretString маскирует значение при форматировании, JSON-сериализации и логировании через slog.
type SecretString string

func (s SecretString) String() string               { return "****" }
func (s SecretString) GoString() string             { return `"****"` }
func (s SecretString) MarshalJSON() ([]byte, error) { return json.Marshal("****") }
func (s SecretString) LogValue() slog.Value         { return slog.StringValue("****") }
func (s SecretString) Raw() string                  { return string(s) }

// RedactAttr используется в slog.HandlerOptions.ReplaceAttr для маскирования чувствительных ключей.
func RedactAttr(sensitiveKeys ...string) func([]string, slog.Attr) slog.Attr {
	blocked := make(map[string]struct{}, len(sensitiveKeys))
	for _, k := range sensitiveKeys {
		blocked[strings.ToLower(k)] = struct{}{}
	}
	return func(_ []string, a slog.Attr) slog.Attr {
		if _, ok := blocked[strings.ToLower(a.Key)]; ok {
			return slog.String(a.Key, "***REDACTED***")
		}
		return a
	}
}
