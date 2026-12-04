# syntax=docker/dockerfile:1.7

# Stage 1: Сборка бинарника RaftKV (с PIE и -s -w, сохраняющим runtime.pclntab) и Delve
FROM golang:1.24-alpine AS builder
WORKDIR /src

COPY go.mod ./
RUN go mod download

COPY . .
RUN CGO_ENABLED=0 GOOS=linux GOARCH=amd64 \
    go build -buildmode=pie -trimpath -ldflags="-s -w" \
    -o /out/raftkv ./final/cmd/raftkv

RUN CGO_ENABLED=0 go install github.com/go-delve/delve/cmd/dlv@v1.24.0

# Stage 2: Минимальный production-образ Distroless (содержит /etc/ssl/certs/ca-certificates.crt и nonroot UID 65532)
FROM gcr.io/distroless/static-debian12:nonroot AS runtime
COPY --from=builder /out/raftkv /usr/local/bin/raftkv
USER 65532:65532
EXPOSE 8443
ENTRYPOINT ["/usr/local/bin/raftkv"]

# Stage 3: Отладочный образ с Delve (скомпилирован на этапе builder, а не через go install в alpine)
FROM alpine:3.20 AS debug
RUN apk add --no-cache ca-certificates bash curl
COPY --from=builder /out/raftkv /usr/local/bin/raftkv
COPY --from=builder /go/bin/dlv /usr/local/bin/dlv
EXPOSE 8443 2345
ENTRYPOINT ["/usr/local/bin/dlv", "exec", "/usr/local/bin/raftkv", "--headless", "--listen=:2345", "--api-version=2"]
