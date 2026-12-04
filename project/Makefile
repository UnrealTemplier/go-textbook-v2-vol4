.PHONY: test vet race build

test:
	go test -v ./...

vet:
	go vet ./...

race:
	go test -race -count=1 ./...

build:
	CGO_ENABLED=0 go build -buildmode=pie -trimpath -ldflags="-s -w" -o bin/raftkv ./final/cmd/raftkv
