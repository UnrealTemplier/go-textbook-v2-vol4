# Том 4. Распределённые системы и Production-инженерия

> CAP/PACELC, Raft и Paxos, кворумы и отказоустойчивость, AppSec и криптография, Observability (Prometheus, OpenTelemetry, slog), Linux HighLoad, Nginx, Docker и Kubernetes.

* **Серия:** `go-textbook-v2` (Том 4 из 7)
* **Входные требования:** Пройдены Тома 1–3 (Go, базы данных, промышленный бэкенд, архитектура и брокеры).
* **Целевая версия Go:** `Go 1.22–1.24`
* **Движок:** `html-textbook-engine` (100% Offline-First, сборка в `dist/` для `file:///` и GitHub Pages)

## Сквозной проект тома (`project/`)

RaftKV — отказоустойчивый распределённый KV-кластер с mTLS, Prometheus/OpenTelemetry и деплоем в Kubernetes

Запуск тестов проекта:
```bash
cd project && go test ./...
```

## Сборка и проверка локально

```bash
python3 -m pip install -r requirements.txt
python3 -m engine.build --all --strict
python3 -m engine.audit --strict --no-mermaid-runtime
```

Открыть локально: `xdg-open dist/index.html`.
