# Том 4. Распределённые системы и Production-инженерия

> CAP/PACELC, Raft (Pre-Vote, Log Compaction & Snapshots) и Paxos, кворумы и отказоустойчивость, AppSec и криптография Go 1.24 (`os.Root`, `crypto/ecdh`, mTLS SPIFFE), Observability (Prometheus, OpenTelemetry, `slog`), Linux HighLoad, Nginx, Envoy, Docker и Kubernetes (`StatefulSet`, `Gateway API`, `Cilium eBPF`).

* **Версия:** `0.9.0` (контент, сквозной проект и иллюстрации собраны и проверены; впереди Фактчек v5 → `1.0.0`)
* **Серия:** `go-textbook-v2` (Том 4 из 7)
* **Входные требования:** Пройдены Тома 1–3 (Go, базы данных, промышленный бэкенд, архитектура и брокеры).
* **Целевая версия Go:** `Go 1.22–1.24` (`go 1.24` в `project/go.mod`)
* **Объём:** 10 модулей, 124 урока (+ 10 вводных страниц разделов `00. О разделе.md` = 134 страницы, 237 тыс. слов), 145 диаграмм Mermaid и 50 инженерных SVG-иллюстраций (10 обложек + 40 технических схем).
* **Движок:** `html-textbook-engine` v1.19.0 (100% Offline-First, сборка в `dist/` для `file:///` и GitHub Pages)

---

## Содержание тома (10 линейных модулей)

| № | Раздел | Уроков | Ключевые темы | Шаг `RaftKV` |
|---:|---|---:|---|---|
| **1** | Природа распределённых систем, время и CAP/PACELC | 10 | Partial Failure, Tail Latency, NTP/PTP, монотонное время, HLC, CAP, PACELC | `step01/` |
| **2** | Консенсус — Raft, Paxos, кворумные блокировки и выбор лидера | 11 | FLP, Raft Pre-Vote, AppendEntries/Figure 8, ReadIndex, Log Compaction, Paxos, Redis Lua + Fencing | `step02/` |
| **3** | Модели согласованности, кворумы, Vector Clocks и CRDT | 11 | Linearizability, RYW с `uint64` LSN, кворумы `N/W/R`, 2-pass Read Repair, VectorClock, CRDT без AB-BA | `step03/` |
| **4** | Отказоустойчивость, Chaos Engineering и динамика распределённых сервисов | 13 | DNS/Keep-Alive, `atomic.Pointer[T]`, Full Jitter, Circuit Breaker, Bulkhead, Load Shedding, Singleflight, Chaos | `step04/` |
| **5** | Криптография Go, TLS 1.3, mTLS, аутентификация и авторизация | 13 | STRIDE, AEAD, `bigmod`/`ecdh`, TLS 1.3 + Rapid Reset, SPIFFE mTLS, Argon2id PHC, EdDSA JWT, OAuth 2.0, RBAC | `step05/` |
| **6** | AppSec — уязвимости, защита API, секреты и Supply Chain | 13 | SQL/Cmd Injection, CSRF, SSRF, `os.OpenRoot`, TOCTOU, CORS `Vary`, Anti-Replay, `SecretString`, Vault, `govulncheck` | `step06/` |
| **7** | Observability — метрики Prometheus, SLO, логирование и OpenTelemetry | 14 | `r.Pattern`, Recording Rules, `Unwrap()` Flusher, Burn Rate `14.4 = 2%/ч`, `slog`, SemConv v1.26+, `SetStatus`, `trace.Link` | `step07/` |
| **8** | Алертинг, отладка распределённых систем, инциденты и постмортемы | 10 | `AsyncLogHandler` drain, Multi-window Burn Rate, порог GC `> 0.05`, cgroups `GOMEMLIMIT`, `kubectl debug`, Postmortem | `step08/` |
| **9** | Linux в продакшене, Nginx, Envoy и контейнеризация Docker | 14 | `madvise`, `gsignal` / `SIG_DFL`, `wb_workfn`, `SetMaxThreads`, `hchan` без `epoll`, Nginx `SO_REUSEPORT`, `httputil.Rewrite`, `distroless`, `dlv` | `deploy/docker/`, `deploy/nginx/` |
| **10** | Kubernetes, Service Mesh, деплой и финал RaftKV | 15 | gRPC L4 vs L7, своп `..data`, Gateway API, `automaxprocs`, `StatefulSet`, Cilium eBPF, Service Mesh, GitOps, финал `RaftKV` | `final/`, `deploy/k8s/` |

---

## Практика и сквозной проект (`project/` + два Git-репозитория)

Том использует двухрепозиторный стандарт практики:
* **Тетрадь упражнений и экспериментов:** `~/go-textbook-v2-practice-vol4/` (`module practice/vol4`, неизменяемые подпапки `m01/`..`m10/`).
* **Сквозной проект читателя:** `~/raftkv/` (`module raftkv`), развивающийся по веткам и тегам `v0.1.0-step01`..`v0.8.0-step08`, `v1.0.0`.
* **Эталонный снимок проекта в учебнике:** `project/` (`step01/`..`step08/`, `final/`, `deploy/`).

Запуск всех тестов эталонного проекта с детектором гонок:
```bash
cd project && go vet ./... && go test -race -count=1 ./...
```

## Сборка и строгая проверка

```bash
python3 -m pip install -r requirements.txt
python3 book/tools/check_style_vol4.py sources
python3 -m engine.build --all --strict
python3 -m engine.audit --strict --katex-runtime       # локально (нужен Firefox)
python3 -m engine.audit --strict --no-mermaid-runtime  # базовый аудит (как в CI)
```

Открыть локально: `xdg-open dist/index.html`.
