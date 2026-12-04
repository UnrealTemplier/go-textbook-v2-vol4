package main

import (
	"context"
	"errors"
	"fmt"
	"net/http"
	"os"
	"os/signal"
	"syscall"
	"time"

	"github.com/UnrealTemplier/go-textbook-v2-vol4/project/final"
)

func main() {
	cluster, err := final.NewRaftKVCluster([]string{"n1", "n2", "n3"}, os.Stdout)
	if err != nil {
		fmt.Fprintf(os.Stderr, "init cluster: %v\n", err)
		os.Exit(1)
	}

	addr := os.Getenv("RAFTKV_ADDR")
	if addr == "" {
		addr = ":8443"
	}

	srv := &http.Server{
		Addr:              addr,
		Handler:           cluster.Handler(),
		ReadHeaderTimeout: 5 * time.Second,
		ReadTimeout:       10 * time.Second,
		WriteTimeout:      10 * time.Second,
		IdleTimeout:       60 * time.Second,
	}

	ctx, stop := signal.NotifyContext(context.Background(), syscall.SIGINT, syscall.SIGTERM)
	defer stop()

	go func() {
		if err := srv.ListenAndServe(); err != nil && !errors.Is(err, http.ErrServerClosed) {
			fmt.Fprintf(os.Stderr, "http listen: %v\n", err)
			stop()
		}
	}()

	<-ctx.Done()
	shutCtx, cancel := context.WithTimeout(context.Background(), 10*time.Second)
	defer cancel()
	_ = srv.Shutdown(shutCtx)
	cluster.Shutdown()
}
