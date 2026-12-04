# Сквозной проект · Том 4 · `RaftKV`

**Проект:** `RaftKV` — отказоустойчивый распределённый KV-кластер и координатор на алгоритме Raft с защитным периметром AppSec, mTLS (SPIFFE SAN + TLS 1.3), стеком Observability (Prometheus + OpenTelemetry + `slog`) и артефактами развёртывания (Docker, Nginx, Kubernetes).  
**Целевая версия Go:** `Go 1.24` *(0 внешних зависимостей — все тесты проходят под `go test -race ./...` без сети и Docker)*.  
**Двухрепозиторный стандарт:** `project/` содержит **эталонные снимки** шагов (`step01/`..`step08/`, `final/`, `deploy/`). Свой собственный развивающийся проект читатель ведёт в отдельном Git-репозитории `~/raftkv/` (ветки и теги `v0.1.0-step01`..`v0.8.0-step08`, `v1.0.0`), а учебные эксперименты и упражнения — в тетради `~/go-textbook-v2-practice-vol4/`.

## Карта шагов

| Каталог / файл | Модули Тома 4 | Что добавляется на этом шаге |
|---|---|---|
| `step01/` | Модуль 1 | Симулятор сети `NetSim` (пакеты, потери, разрывы) и гибридные часы `HLC` |
| `step02/` | Модуль 2 | Консенсус Raft: выборы лидера, **Pre-Vote**, репликация, **Snapshotting & Log Compaction**, `ReadIndex` |
| `step03/` | Модуль 3 | Кворумное хранилище `N/W/R`, `ReadWithRepair`, `uint64` LSN Read-Your-Writes, `VectorClock` без `copylocks`, CRDT `GCounter`/`PNCounter` без дедлоков |
| `step04/` | Модуль 4 | `CircuitBreaker` (`ErrOpenState`/`ErrTooManyRequests`), `Retry` с Full Jitter, `Singleflight[T]`, `Bulkhead`, `LoadShedder`, `HotConfig` (`atomic.Pointer[T]`) |
| `step05/` | Модуль 5 | X.509 CA + SPIFFE SAN mTLS (TLS 1.3), `crypto/ecdh` + AES-256-GCM, `crypto/rand.Text()`, PHC KDF, Ed25519 JWT и RBAC/ABAC |
| `step06/` | Модуль 6 | SSRF-клиент, Go 1.24 `os.OpenRoot`, Anti-Replay (HMAC до nonce), CORS с `Vary: Origin`, `SecretString` `slog.LogValuer` и `RedactAttr` |
| `step07/` | Модуль 7–8 | Prometheus-метрики (`r.Pattern`, `StatusRecorder.Unwrap`), Burn Rate `14.4 = 2%/ч`, W3C `traceparent` + `Baggage` + `Span.SetStatusError`, 4-методный `TraceLogHandler` и `AsyncLogHandler` с дренажем |
| `step08/` | Модуль 8–10 | `/healthz`/`/readyz`, `httputil.ReverseProxy.Rewrite`, ConfigMap `..data` reloader и `GracefulShutdown` |
| `final/` | Модуль 10 (финал) | Полный кластер `RaftKVCluster` и бинарник `cmd/raftkv/main.go` с end-to-end mTLS failover тестами |
| `deploy/` | Модули 8–10 | Multi-stage `Dockerfile` (`distroless` + `dlv`), `nginx/raftkv.conf`, `observability/` (Recording Rules & Alerts), `k8s/` (`StatefulSet`, `PDB`, `NetworkPolicy`, `Gateway API`) |

## Проверка и запуск

```bash
go vet ./...
go test -race -count=1 ./...
go run ./final/cmd/raftkv
```
