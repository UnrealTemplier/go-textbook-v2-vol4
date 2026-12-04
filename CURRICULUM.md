# Детальное оглавление Тома 4 (`go-textbook-v2-vol4`)

> **Название тома:** Том 4. Распределённые системы и Production-инженерия  
> **Целевая версия Go:** `Go 1.22–1.24` (`go 1.24` в `project/go.mod`)  
> **Сквозной проект:** `RaftKV` (`project/step01/` … `project/step08/`, `project/final/`, `project/deploy/`) — отказоустойчивый распределённый KV-кластер и координатор на Raft (Pre-Vote, Log Compaction и Snapshots) с кворумными операциями, Circuit Breaker / Retry с Full Jitter / Singleflight / Bulkhead, mTLS (X.509 SAN + SPIFFE + TLS 1.3), RBAC/Ed25519 JWT, AppSec (`os.OpenRoot`, Anti-Replay, SSRF-shield, `SecretString`), Prometheus + OpenTelemetry + `slog`, Graceful Shutdown, multi-stage `distroless`/`debug` Docker, Nginx и Kubernetes (`StatefulSet`, `PDB`, `NetworkPolicy`, `Gateway API`). Все Go-тесты проходят под `go test -race ./...` без внешних зависимостей.  
> **Объём:** 10 модулей, **124 урока** (+ 10 вводных страниц разделов `00. О разделе.md` = 134 файла). Бюджет урока: **1 500–2 300 слов**, 2–3 упражнения с `> [!solution]` и врезки `> [!practice] Попробуй руками`.  
> **Стандарты стиля:** `../STYLE_GUIDE.md` (60% GoPL / 30% UNIX Memoir / 10% Петцольд), `../QUOTES_BANK.md`, автопроверка `book/tools/check_style_vol4.py`.  
> **Практика читателя (двухрепозиторный стандарт):** тетрадь `~/go-textbook-v2-practice-vol4/` (`module practice/vol4`, неизменяемые подпапки `mXX/YY-slug/NN-...`) + отдельный Git-репозиторий проекта `~/raftkv/` (`module raftkv`, ветки `feat/*` и теги `v0.1.0-step01`..`v0.8.0-step08`, `v1.0.0`).

---

## Карта вводимых понятий по модулям (линейный контракт)

| Модуль | Каталог в `sources/` | Уроков | Ключевые вводимые понятия | Шаг `RaftKV` |
|---:|---|---:|---|---|
| **1** | `1. Природа распределённых систем, время и CAP_PACELC` | 10 | Partial failure, Fallacies of Distributed Computing, хвостовые задержки, физические часы NTP/PTP, clock drift, монотонное время в Go (`time.Since`), часы Лэмпорта и HLC, CAP-теорема, PACELC, детерминированный симулятор сети `NetSim` | `step01/` |
| **2** | `2. Консенсус — Raft, Paxos, кворумные блокировки и выбор лидера` | 11 | Проблема консенсуса и FLP, роли Raft и термы, выборы лидера и Split Vote, **Pre-Vote**, репликация журнала и откат конфликтов, безопасность Raft и Linearizable ReadIndex, **Log Compaction и Snapshotting**, Paxos (Multi-Paxos), распределённые блокировки (Redis Lua, fencing tokens, etcd lease), выбор лидера в продакшене | `step02/` |
| **3** | `3. Модели согласованности, кворумы, Vector Clocks и CRDT` | 11 | Линеаризуемость, последовательная и причинная согласованность, Read-Your-Writes с `uint64` LSN, Strong vs Eventual Consistency, кворумы `N/W/R` и фоновая репликация, Read Repair без пропуска равных меток, Vector Clocks без `copylocks`, разрешение конфликтов (LWW vs Siblings), CRDT (G-Counter, PN-Counter без AB-BA deadlock, OR-Set), 2PC/3PC и границы распределённых транзакций, границы сервисов и Data Ownership | `step03/` |
| **4** | `4. Отказоустойчивость, Chaos Engineering и динамика распределённых сервисов` | 13 | Коммуникации сервисов и эволюция контрактов без дублей Тома 3, Service Discovery (DNS/K8s, миф кэша в `net`, Keep-Alive), динамическая конфигурация (`atomic.Pointer[T]`), Retry с Full Jitter и безопасным `IsTransient`, таймауты и error-канал, Circuit Breaker (`ErrOpenState`/`ErrTooManyRequests`), Bulkhead, Load Shedding и Adaptive Concurrency, `Singleflight` против Thundering Herd, Traffic Shaping и Token Bucket по `SplitHostPort`, Graceful Degradation и Health Probes без каскада, Chaos Engineering, границы микросервисов (ссылки на Том 3) | `step04/` |
| **5** | `5. Криптография Go, TLS_1_3, mTLS, аутентификация и авторизация` | 13 | Threat Modeling и Attack Surface, OWASP Top 10 для бэкенда, принцип наименьших привилегий и Zero Trust, симметричная криптография и AEAD (AES-GCM, ChaCha20), асимметрия (`bigmod`, `nistec`, `crypto/ecdh`, запрет `rsa1024min` в Go 1.24), `crypto/rand.Int` и `crypto/rand.Text()`, подписи Ed25519 и HMAC, TLS 1.3 под капотом (включая HTTP/2 Rapid Reset), PKI и mTLS (SAN/SPIFFE вместо CN), пароли и PHC Argon2id (RFC 9106), Session vs JWT (`RegisteredClaims.Subject`), Access/Refresh ротация, OAuth 2.0 + PKCE + OIDC (`oauth2.Token`), RBAC и ABAC | `step05/` |
| **6** | `6. AppSec — уязвимости, защита API, секреты и Supply Chain` | 13 | SQL/Command Injection (`cmd.Cancel`/`WaitDelay` + `Setpgid`), XSS/CSRF (`CrossOriginProtection`), SSRF (нормализация IPv4 до проверки), Path Traversal и Go 1.24 `os.Root`/`os.OpenRoot`, Deserialization и `maxNestingDepth = 10000`, Race Condition и TOCTOU (границы `-race`), строгая валидация и DDoS/API Rate Limiting, CORS c `Vary: Origin`, API Keys (`sk_live_<id>_<sec>`) и Anti-Replay (HMAC до nonce), Secure Headers, Secrets Management (`mmap` vs `mlock`, `SecretString` `LogValuer`), HashiCorp Vault и ротация ключей, Supply Chain (`govulncheck`, SBOM, `gosec`, SAST) | `step06/` |
| **7** | `7. Observability — метрики Prometheus, SLO, логирование и OpenTelemetry` | 14 | Три столпа Observability, кардинальность и стоимость метрик (`r.Pattern` вместо `r.URL.Path`), типы метрик Prometheus (Counter, Gauge/GaugeFunc, Histogram, Native Histograms), архитектура Prometheus и Recording Rules, экспорт метрик в Go (`client_golang`, `Unwrap()` для `Flusher`/`Hijacker`), метки, Info-метрика (`group_left`) и Exemplars, SLI/SLO/SLA и точный Burn Rate (`14.4 = 2%/час`), структурированное логирование `slog` (eager eval, `Enabled`, `LogValuer`, `ReplaceAttr`), уровни логов и аудит, агрегация логов (Loki, Vector, ClickHouse), распределённый трейсинг и OTel SDK (SemConv v1.26+, `SetStatus`, `trace.Link`), распространение контекста W3C `traceparent` и immutable `Baggage`, Correlation ID, выбор бэкенда трейсинга (Jaeger, Tempo) | `step07/` |
| **8** | `8. Алертинг, отладка распределённых систем, инциденты и постмортемы` | 10 | Надёжные структуры `slog.Handler` с дренажем буфера и склейкой стектрейсов паник, проектирование алертов (Multi-window Burn Rate, физика `rate(go_gc_duration_seconds_sum) > 0.05`), борьба с Alert Fatigue (Noise vs Signal), отладка распределённых систем и инциденты в Go (утечки горутин, error-каналы, `WithoutCancel`), наблюдаемость в Kubernetes (cgroups, почему Go 1.24 не читает `GOMEMLIMIT` сам, `automemlimit`, `automaxprocs`, `madvise`), мониторинг и логи инфраструктуры, траблшутинг продакшена (`kubectl debug`, `kubectl logs --previous`, `pprof`, eBPF), Zero-Downtime, управление инцидентами и Security Incident Response, Blameless Postmortem, сборка наблюдаемости в `RaftKV` | `step08/` (наблюдаемость) |
| **9** | `9. Linux в продакшене, Nginx, Envoy и контейнеризация Docker` | 14 | Среда выполнения Go в Linux, процессы, сигналы (`SIGINT`/`SIGTERM` -> `SIG_DFL` 130/143, `gsignal`, `Setuid` `AllThreadsSyscall`), файловая система Linux, `wb_workfn`, потоки ОС `SetMaxThreads` и POSIX `fcntl`, права доступа, Linux capabilities и systemd, сетевой стек Linux (`epoll`, `netpoller`, каналы `hchan` без `epoll`, `SO_REUSEPORT` 4.5+, `ss`/`tcpdump`/`sudo`), архитектура Nginx (master/worker, `#` комментарии), Reverse Proxy (`httputil.ReverseProxy.Rewrite`) и балансировка L4/L7 (опасность `non_idempotent`), TLS Termination (`r.Host`) и кэширование в Nginx, Envoy и sidecar-прокси, контейнеризация (namespaces, cgroups v2, OverlayFS, явный `GOMEMLIMIT`), Dockerfile best practices (`-buildmode=pie`, `runtime.pclntab` при `-s -w`), Multi-stage сборки и Delve-отладка, сети Docker (`netgo` vs `netcgo`, glibc DNS), Volumes и безопасность контейнеров (`distroless` с CA vs `scratch`, non-root) | `deploy/docker/`, `deploy/nginx/` |
| **10** | `10. Kubernetes, Service Mesh, деплой и финал RaftKV` | 15 | Архитектура Kubernetes (Control Plane, etcd, kubelet, Dual-stack IPv6), Pod/Deployment/Service и балансировка gRPC L4 vs L7, ConfigMap/Secret и hot-reload через симлинк `..data`, Ingress и современный **Gateway API** (`HTTPRoute`), масштабирование HPA/VPA и CFS CPU Throttling (`automaxprocs`), StatefulSet, PVC и кворумные базы (`Ready`-последовательность, PDB), сети Kubernetes (`kube-proxy` iptables/IPVS vs **Cilium eBPF CNI**), Network Policies и Zero Trust, Service Mesh (Istio, Linkerd, Ambient Mesh) и Traffic Shaping, Rolling Updates, Blue-Green и Canary деплой, деплой и `CI/CD` для кластерных сервисов, монорепозиторий vs полирепозиторий и общие библиотеки (кратко), антипаттерны распределённых систем (атомарный `SET NX`, `resp.Body.Close`), **Финал `RaftKV`**: сборка полного кластера с mTLS, RBAC, OTel/Prometheus и K8s, итоги Тома 4 и мостик к Тому 5 | `step08/` + `final/` + `deploy/k8s/` |

---

## Границы «Одного канонического дома» (что ушло в другие тома)

* **Том 1:** базовый `net/http`, старт `slog`, горутины/каналы/`context`, базовые сокеты и `Dockerfile`.
* **Том 2:** `database/sql`, `pgx`, индексы, транзакции и MVCC/WAL в БД, шардирование/репликация со стороны SQL и NoSQL-движков.
* **Том 3:** REST/OpenAPI/gRPC, Testcontainers/Fuzzing/CI, Clean/Hexagonal/DDD, брокеры RabbitMQ/Kafka/NATS, Temporal, **Transactional Outbox/Inbox, Saga, CQRS, Event Sourcing, API Gateway и BFF** (в Томе 4 при смежных упоминаниях даются только краткий срез распределённого контекста и текстовые ссылки на Том 3).
* **Том 5 (будущий):** глубокое устройство Go Runtime (`GMP`, `netpoller`, Tricolor GC, Escape Analysis, `hchan`, `pclntab` по исходникам рантайма), глубокий Linux/CPU, `pprof`/`go tool trace`/Delve в деталях.

---

## Реестр Zero Knowledge Loss (учёт всех доноров → 124 урока Тома 4)

> Учтены **100% целевых доноров** из `/home/ut/work/go-textbook/sources/`:  
> **M14** (74 ст.: 67 перенесено и улучшено здесь + 7 из `M14.09 Паттерны` учтены в Томе 3), **M17** (42 ст. полностью), **M18** (25 ст. полностью), **M19** (31 ст. полностью), плюс профильные перекрытия **M3** (ст. 18–19, 27–30, 32–35, 40–42), **M6** (ст. 16, 37–38), **M8** (ст. 22–25), **M9** (ст. 14, 18–20, 29–31, 37–41), **M10** (ст. 11, 28–32, 35), **M11** (ст. 4, 29–30, 33–34, 36–40, 44–45, 49).

### Модуль 1. `1. Природа распределённых систем, время и CAP_PACELC` (10 уроков)
| Урок в Томе 4 | Исходные доноры (`~/work/go-textbook/sources/`) |
|---|---|
| `1. Почему распределённые системы сложны и что строит проект RaftKV.md` | `14.../01. Основы/1. Обзор раздела. Почему распределенные системы сложны.md` + `14.../10. Итог/1...md` (часть 1) |
| `2. Восемь заблуждений о сети и фундаментальные проблемы распределённых систем.md` | `14.../01. Основы/2. Проблемы распределенных систем.md` + `14.../01. Основы/3. Latency и network fallacies.md` |
| `3. Частичный отказ (Partial Failure), детекторы сбоев и таймауты.md` | `14.../01. Основы/4. Partial failure.md` |
| `4. Хвостовые задержки (Tail Latency) и усиление в веерных запросах.md` | `14.../01. Основы/3. Latency и network fallacies.md` (усиление + Hedged Requests) |
| `5. Физическое время в кластере — NTP, PTP, дрейф часов и монотонное время в Go.md` | `14.../01. Основы/5. Time и clock drift.md` |
| `6. Логическое время — часы Лэмпорта и Hybrid Logical Clocks (HLC).md` | `14.../01. Основы/5. Time и clock drift.md` (логические часы + HLC) + `project/step01/hlc.go` |
| `7. Согласованность против доступности — формализация дилеммы.md` | `14.../01. Основы/6. Consistency vs availability.md` |
| `8. Теорема CAP на практике — что именно происходит при сетевом разрыве.md` | `14.../01. Основы/7. CAP теорема на практике.md` + `11.../30. CAP теорема...md` |
| `9. Модель PACELC — цена согласованности в штатном режиме.md` | `14.../01. Основы/8. PACELC.md` |
| `10. Практика RaftKV step01 — детерминированный симулятор сети NetSim и HLC.md` | `project/step01/` |

### Модуль 2. `2. Консенсус — Raft, Paxos, кворумные блокировки и выбор лидера` (11 уроков)
| Урок в Томе 4 | Исходные доноры |
|---|---|
| `1. Зачем нужен консенсус — теорема FLP и задача согласования состояния.md` | `14.../02. Консенсус/1. Зачем нужен consensus.md` |
| `2. Raft — архитектура, состояния узлов, термы и инварианты.md` | `14.../02. Консенсус/2. Raft. Основы.md` |
| `3. Выборы лидера в Raft — таймеры, Split Vote и протокол Pre-Vote.md` | `14.../02. Консенсус/3. Raft. Leader election.md` + Blind Spot `Pre-Vote` (`14-gemini-scout`) |
| `4. Репликация журнала в Raft — AppendEntries, commitIndex и откат конфликтов.md` | `14.../02. Консенсус/4. Raft. Log replication.md` |
| `5. Безопасность Raft, ReadIndex и линейное чтение без записи в журнал.md` | `14.../02. Консенсус/5. Raft. Safety и гарантии.md` |
| `6. Снапшоты и компактизация журнала (Log Compaction) в Raft.md` | Blind Spot `Snapshotting & Log Compaction` (`14-gemini-scout`) + `project/step02/` |
| `7. Paxos обзорно — Single-Decree, Multi-Paxos и сравнение с Raft.md` | `14.../02. Консенсус/6. Paxos обзорно.md` |
| `8. Распределённые блокировки — Redis SET NX, Lua-разблокировка, Redlock и fencing tokens.md` | `14.../02. Консенсус/7. Distributed locks.md` |
| `9. Выбор лидера и lease-координаторы в продакшене — etcd и ZooKeeper.md` | `14.../02. Консенсус/8. Leader election в системах.md` |
| `10. Проектирование реплицируемого автомата состояний (RSM) на Go.md` | `14.../02. Консенсус/4..5` + практический RSM |
| `11. Практика RaftKV step02 — движок Raft с Pre-Vote и снапшотами.md` | `project/step02/` |

### Модуль 3. `3. Модели согласованности, кворумы, Vector Clocks и CRDT` (11 уроков)
| Урок в Томе 4 | Исходные доноры |
|---|---|
| `1. Спектр моделей согласованности — от Linearizability до Eventual.md` | `14.../03. Данные и согласованность/1. Consistency модели.md` + `11.../29. Consistency модели...md` |
| `2. Read-Your-Writes и Monotonic Reads — маршрутизация с uint64 LSN.md` | `14.../03. Данные и согласованность/1. Consistency модели.md` (фикс LSN `uint64`) |
| `3. Strong против Eventual Consistency и корректный расчёт кворума.md` | `14.../03. Данные и согласованность/2. Strong vs eventual consistency.md` (фикс `len(replicas)+1`) |
| `4. Кворумы N, W, R и фоновая репликация (Sloppy Quorums и Hinted Handoff).md` | `14.../03. Данные и согласованность/4. Quorum.md` (фикс отмены записи) |
| `5. Read Repair и Anti-Entropy (Merkle Trees) без пропуска равных меток.md` | `14.../03. Данные и согласованность/3. Read repair.md` (фикс равных меток) |
| `6. Vector Clocks — отслеживание причинности и защита от copylocks.md` | `14.../03. Данные и согласованность/5. Vector clocks.md` |
| `7. Разрешение конфликтов — LWW, Siblings и слияние состояний по указателю.md` | `14.../03. Данные и согласованность/6. Conflict resolution.md` (фикс `copylocks`) |
| `8. CRDT — математика полурешёток, G-Counter, PN-Counter и OR-Set без дедлоков.md` | `14.../03. Данные и согласованность/7. CRDT.md` (фикс AB-BA deadlock) |
| `9. Распределённые транзакции — 2PC, 3PC, блокировки координатора и мост к Сагам Тома 3.md` | `14.../03. Данные и согласованность/8. Distributed transactions.md` |
| `10. Границы микросервисов и Data Ownership — почему распределённый монолит хуже монолита.md` | `14.../04. Микросервисы/1..3` |
| `11. Практика RaftKV step03 — кворумное хранилище, VectorClock и CRDT.md` | `project/step03/` |

### Модуль 4. `4. Отказоустойчивость, Chaos Engineering и динамика распределённых сервисов` (13 уроков)
| Урок в Томе 4 | Исходные доноры |
|---|---|
| `1. Межсервисные взаимодействия, версионирование и совместимость распределённых узлов.md` | `14.../04. Микросервисы/4..7` |
| `2. Service Discovery и DNS в Go — правда о кэшировании и залипании Keep-Alive.md` | `14.../04. Микросервисы/8. Service discovery.md` + `11.../34. Service Discovery...md` + `3.../30` |
| `3. Динамическая конфигурация без блокировок — atomic.Pointer[T] и горячая перезагрузка.md` | `14.../04. Микросервисы/9. Configuration management.md` |
| `4. Таймауты, распространение дедлайнов и отклик через error-канал.md` | `14.../05. Надежность/3. Timeout.md` + `9.../31` + `11.../36` |
| `5. Retry и Exponential Backoff с Full Jitter — защита от Retry Storm.md` | `14.../05. Надежность/2. Retry и backoff.md` + `9.../29` + `11.../36` (без deprecated `Temporary()`) |
| `6. Circuit Breaker — конечный автомат, gobreaker и ErrTooManyRequests.md` | `14.../05. Надежность/1. Circuit breaker.md` + `9.../30` + `11.../36` |
| `7. Bulkhead и изоляция ресурсов — пулы, семафоры и защита соседей.md` | `14.../05. Надежность/4. Bulkhead.md` + `11.../37` |
| `8. Load Shedding, Backpressure и адаптивное ограничение конкурентности.md` | `14.../05. Надежность/5. Load shedding.md` |
| `9. Singleflight и защита от эффекта стада бизонов (Thundering Herd).md` | Blind Spot `singleflight` (`14-gemini-scout`) + `project/step04/singleflight.go` |
| `10. Traffic Shaping и Rate Limiting в распределённой среде — SplitHostPort и Token Bucket.md` | `14.../06. Сеть/5. Traffic shaping.md` + `14.../06. Сеть/6. Rate limiting.md` + `11.../38` |
| `11. Health Checks и Graceful Degradation без каскадных отказов.md` | `14.../05. Надежность/6..7` |
| `12. Chaos Engineering — контролируемые инъекции сбоев, fault injection и Game Days.md` | `14.../05. Надежность/8. Chaos engineering.md` + `10.../35` + `11.../49` |
| `13. Практика RaftKV step04 — библиотека отказоустойчивости и ChaosTransport.md` | `project/step04/` |

### Модуль 5. `5. Криптография Go, TLS_1_3, mTLS, аутентификация и авторизация` (13 уроков)
| Урок в Томе 4 | Исходные доноры |
|---|---|
| `1. Безопасность как часть архитектуры — Threat Modeling, STRIDE и Attack Surface.md` | `17.../01. Фундамент/1..2` + `11.../44` |
| `2. OWASP Top 10, принцип наименьших привилегий и Zero Trust в микросервисах.md` | `17.../01. Фундамент/3, 5` + `11.../45` |
| `3. Основы криптографии и симметричное шифрование AEAD (AES-GCM, ChaCha20) в Go.md` | `17.../03. Криптография/1, 2, 4` (часть 1) + `6.../38` |
| `4. Асимметричная криптография в современном Go — bigmod, nistec, crypto_ecdh и rsa1024min.md` | `17.../03. Криптография/2, 4` (часть 2) + Blind Spots `crypto/ecdh`, `rsa1024min` |
| `5. Цифровые подписи, HMAC-SHA256, subtle.ConstantTimeCompare и crypto_rand.md` | `17.../03. Криптография/5..6` + `6.../37` |
| `6. TLS_1_3 и HTTPS под капотом — Handshake, ключи сессии и HTTP_2 Rapid Reset.md` | `17.../03. Криптография/3` + `3.../18` + Blind Spot `CVE-2023-44487` |
| `7. PKI, сертификаты X.509 и mTLS в Go — SAN и SPIFFE вместо CommonName.md` | `14.../06. Сеть/3. mTLS.md` + `3.../19` + `10.../29` |
| `8. Пароли и KDF — bcrypt, Argon2id и канонический формат PHC (RFC 9106).md` | `17.../02. Аутентификация и авторизация/1..2` |
| `9. Аутентификация против авторизации — Session-based Auth в распределённой среде.md` | `17.../01. Фундамент/4` + `17.../02.../7` |
| `10. JWT под капотом — алгоритмы EdDSA_RS256, RegisteredClaims.Subject и ловушки валидации.md` | `17.../02.../3` + `9.../19` |
| `11. Access и Refresh токены — ротация, отзыв и распределённая защита на Redis Lua.md` | `17.../02.../4` |
| `12. OAuth_2_0, PKCE и OpenID Connect — правильная интеграция go-oidc.md` | `17.../02.../5` + `10.../28` |
| `13. RBAC_ABAC модели авторизации и практика RaftKV step05 (mTLS + Auth).md` | `17.../02.../6` + `9.../20` + `project/step05/` |

### Модуль 6. `6. AppSec — уязвимости, защита API, секреты и Supply Chain` (13 уроков)
| Урок в Томе 4 | Исходные доноры |
|---|---|
| `1. SQL Injection и Command Injection — безопасный os_exec с cmd.Cancel и Setpgid.md` | `17.../04. Уязвимости/1, 4` |
| `2. XSS, CSRF и встроенная защита CrossOriginProtection.md` | `17.../04. Уязвимости/2` |
| `3. SSRF и безопасный http.Client — нормализация IPv4 без бесконечной рекурсии.md` | `17.../04. Уязвимости/3. SSRF.md` |
| `4. Path Traversal и прорыв Go 1.24 — os_Root и os.OpenRoot против гонок симлинков.md` | `17.../04. Уязвимости/5. Path traversal.md` |
| `5. Атаки на десериализацию — парсер JSON, maxNestingDepth и защита от OOM.md` | `17.../04. Уязвимости/6. Deserialization уязвимости.md` |
| `6. Race Condition как уязвимость — TOCTOU, двойные списания и границы -race.md` | `17.../04. Уязвимости/7. Race condition как уязвимость.md` |
| `7. Защита API — строгая валидация, Rate Limiting и DDoS-устойчивость.md` | `17.../05. Безопасность API/1..2` + `3.../33` |
| `8. Безопасность браузерного и сервисного API — CORS с Vary Origin и Secure Headers.md` | `17.../05. Безопасность API/3, 6` |
| `9. API Keys и защита от Replay-атак — порядок проверки HMAC и nonce.md` | `17.../05. Безопасность API/4..5` |
| `10. Управление секретами — переменные, SecretString LogValuer и mmap против mlock.md` | `17.../06. Инфраструктура и секреты/1` + `14.../04. Микросервисы/10` |
| `11. HashiCorp Vault, KMS и ротация ключей шифрования (Envelope Encryption).md` | `17.../06. Инфраструктура и секреты/2..3` |
| `12. Supply Chain, govulncheck, SAST (gosec) и безопасность контейнеров.md` | `17.../06.../4..6` + `17.../07.../1..2` |
| `13. Практика RaftKV step06 — защитный периметр AppSec и security-тесты.md` | `project/step06/` |

### Модуль 7. `7. Observability — метрики Prometheus, SLO, логирование и OpenTelemetry` (14 уроков)
| Урок в Томе 4 | Исходные доноры |
|---|---|
| `1. Что такое Observability и почему традиционного мониторинга недостаточно.md` | `18.../01. Основы/1` + `9.../41` + `11.../39` |
| `2. Три столпа Observability — метрики, логи, трейсы и их взаимная связка.md` | `18.../01. Основы/2..3` |
| `3. Кардинальность и стоимость метрик — почему r.URL.Path взрывает память TSDB.md` | `18.../01. Основы/4` + `18.../02. Метрики/4` |
| `4. Типы метрик — Counter, Gauge, GaugeFunc, Histogram и Native Histograms.md` | `18.../02. Метрики/1` |
| `5. Архитектура Prometheus, PromQL и Recording Rules для долгих интервалов.md` | `18.../02. Метрики/2` |
| `6. Экспорт метрик в Go — client_golang, кастомный Registry и ResponseWriter Unwrap.md` | `18.../02. Метрики/3` |
| `7. SLA_SLO_SLI и Error Budget — точная математика Burn Rate 14.4.md` | `18.../02. Метрики/5` + `11.../4` |
| `8. Структурированное логирование slog — ленивая оценка, Enabled и ReplaceAttr.md` | `18.../03. Логирование/1, 3` + `6.../16` + `9.../14` |
| `9. Уровни логирования, аудит событий безопасности и редактирование секретов.md` | `18.../03. Логирование/2` + `17.../07. Практика/3` |
| `10. Централизованные логи и системы агрегации — Fluent Bit, Vector, Loki и ClickHouse.md` | `18.../03. Логирование/4..5` |
| `11. Распределённый трейсинг и архитектура OpenTelemetry (SemConv v1.26+).md` | `18.../04. Трейсинг/1..2` + `14.../08/6` + `10.../31..32` + `11.../40` |
| `12. Спаны, статусы ошибок SetStatus и асинхронные связи trace.Link.md` | `18.../04. Трейсинг/3` |
| `13. Распространение контекста — W3C Trace Context, immutable Baggage и Exemplars.md` | `18.../04. Трейсинг/4` + `18.../05. Практика/1` + `14.../08/7` |
| `14. Системы трейсинга (Jaeger, Grafana Tempo) и практика RaftKV step07.md` | `18.../04. Трейсинг/5` + `project/step07/` |

### Модуль 8. `8. Алертинг, отладка распределённых систем, инциденты и постмортемы` (10 уроков)
| Урок в Томе 4 | Исходные доноры |
|---|---|
| `1. Промышленные декораторы slog.Handler — Trace ID, дренаж буфера и паники.md` | `14.../08. Практика/5. Логирование в распределенных системах.md` + `18.../05/1` |
| `2. Alerting и алерты на симптомы — Multi-window Burn Rate и реальные пороги GC.md` | `18.../05. Практика/3` |
| `3. Noise vs Signal — борьба с Alert Fatigue и гигиена дашбордов Grafana.md` | `18.../05. Практика/4` |
| `4. Отладка через Observability — корреляция метрик, логов и трейсов в инциденте.md` | `18.../05. Практика/2` + `14.../08. Практика/8` |
| `5. Типовые инциденты Go в распределённых системах — утечки, таймауты, WithoutCancel.md` | `14.../08. Практика/9. Production incidents.md` |
| `6. Наблюдаемость в Kubernetes — cgroups, миф авто-GOMEMLIMIT и automemlimit.md` | `18.../05. Практика/5` + `14.../07/7` |
| `7. Мониторинг и стриминг логов инфраструктуры — Four Golden Signals и node_exporter.md` | `19.../05. Практика/4..5` |
| `8. Траблшутинг продакшена — kubectl debug, logs --previous, pprof и eBPF.md` | `19.../05. Практика/6. Troubleshooting продакшена.md` + `3.../34..35` |
| `9. Реагирование на инциденты (Incident Response) и SecOps-расследования.md` | `17.../07. Практика/4` + `14.../08/9` |
| `10. Blameless Postmortems и культура надёжных систем.md` | `14.../08. Практика/10` + `18.../05/6` + `17.../07/5` |

### Модуль 9. `9. Linux в продакшене, Nginx, Envoy и контейнеризация Docker` (14 уроков)
| Урок в Томе 4 | Исходные доноры |
|---|---|
| `1. Среда выполнения Go в Linux — процессы, виртуальная память и madvise.md` | `19.../01. Linux/1` + Blind Spot `madvise` |
| `2. Сигналы POSIX в Go — SIGINT, SIGTERM, SIG_DFL и что такое gsignal.md` | `19.../01. Linux/2. Процессы и сигналы.md` |
| `3. Файловая система Linux — VFS, writeback kworker, SetMaxThreads и fcntl в SQLite.md` | `19.../01. Linux/3. Файловая система Linux.md` |
| `4. Права доступа, Linux Capabilities, Setuid AllThreadsSyscall и systemd.md` | `19.../01. Linux/4..5` |
| `5. Сетевой стек Linux под Go — сокеты, netpoller, hchan без epoll и firewall nftables.md` | `19.../01. Linux/6` + `3.../32, 40` |
| `6. Архитектура Nginx — event loop, master_worker и SO_REUSEPORT.md` | `19.../02. nginx/1` + `3.../28` |
| `7. Reverse Proxy и балансировка в Nginx — директива proxy_next_upstream и httputil.Rewrite.md` | `19.../02. nginx/2..3` + `3.../27, 29` + `9.../38..39` |
| `8. TLS Termination и кэширование в Nginx — r.Host и синтаксис конфигов.md` | `19.../02. nginx/4..5` |
| `9. Envoy и архитектура sidecar-прокси — xDS и балансировка L4_L7.md` | `14.../06. Сеть/2. Envoy и sidecar.md` + `3.../28` |
| `10. Контейнеризация под капотом — Namespaces, Cgroups v2 и OverlayFS.md` | `19.../03. Docker/1` + `14.../07/1` + `8.../22` |
| `11. Dockerfile best practices для Go — кэш слоёв, -buildmode=pie и runtime.pclntab.md` | `19.../03. Docker/2` + `8.../25` + `9.../37` |
| `12. Multi-stage сборки — distroless с CA, scratch и отладочный образ с Delve.md` | `19.../03. Docker/3` + `8.../23` |
| `13. Сети Docker (netgo против netcgo и glibc DNS) и хранение данных в Volumes.md` | `19.../03. Docker/4..5` |
| `14. Безопасность контейнеров — non-root, seccomp, read-only rootfs и RaftKV deploy.md` | `19.../03. Docker/6` + `17.../06/4` + `project/deploy/docker/` |

### Модуль 10. `10. Kubernetes, Service Mesh, деплой и финал RaftKV` (15 уроков)
| Урок в Томе 4 | Исходные доноры |
|---|---|
| `1. Архитектура Kubernetes — Control Plane, etcd, Kubelet и Dual-stack IPv6.md` | `19.../04. Kubernetes/1` + `14.../07/2` + Blind Spot `Dual-stack IPv6` |
| `2. Pod, Deployment, Service и ловушка балансировки gRPC на уровне L4.md` | `19.../04. Kubernetes/2` + `14.../07/3` + Blind Spot `gRPC L4 vs L7` |
| `3. ConfigMap и Secret — атомарный своп симлинка ..data и hot-reload в Go.md` | `19.../04. Kubernetes/3` + `14.../07/4` |
| `4. Ingress и Kubernetes Gateway API — HTTPRoute против вендорных аннотаций.md` | `19.../04. Kubernetes/4` + Blind Spot `Gateway API` |
| `5. Масштабирование HPA_VPA и CFS CPU Throttling — automaxprocs и Go 1.25.md` | `19.../04. Kubernetes/5` + `14.../07/5` + Blind Spot `CFS/automaxprocs` |
| `6. StatefulSet, PVC, Headless Services и PodDisruptionBudget для кворумных систем.md` | `19.../04. Kubernetes/6` |
| `7. Сети Kubernetes — kube-proxy (iptables_IPVS) против Cilium eBPF CNI.md` | `19.../04. Kubernetes/7` + `14.../07/8` + `3.../41` + Blind Spot `Cilium eBPF` |
| `8. Network Policies и сегментация трафика в кластере.md` | `14.../06. Сеть/4. Network policies.md` |
| `9. Service Mesh — Istio, Linkerd, Ambient Mesh и управление трафиком.md` | `14.../06. Сеть/1. Service mesh.md` + `3.../42` |
| `10. Rolling Updates, Blue_Green и Canary деплой — метрика app_build_info.md` | `19.../05. Практика/2..3` + `14.../07/6` |
| `11. CI_CD и GitOps для распределённых сервисов на Go.md` | `19.../05. Практика/1` + `14.../08/4` |
| `12. Структура микросервисного репозитория — Monorepo vs Polyrepo и Shared Libraries.md` | `14.../08. Практика/1..3` |
| `13. Антипаттерны распределённых систем — TOCTOU идемпотентности и утечки сокетов.md` | `14.../09. Паттерны/7. Anti patterns микросервисов.md` |
| `14. Финал RaftKV — сквозная сборка кластера с mTLS, RBAC, OTel и деплоем в K8s.md` | `project/step08/`, `project/final/`, `project/deploy/k8s/` |
| `15. Итоги Тома 4 — от одного бинарника к отказоустойчивому кластеру и мостик к Тому 5.md` | `19.../05. Практика/7` + `14.../10/1` |
