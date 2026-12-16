package main

import (
	"context"
	"encoding/json"
	"log"
	"math/rand/v2"
	"net/http"
	"os"
	"os/signal"
	"syscall"
	"time"
)

var levels = []string{"INFO", "WARN", "ERROR", "DEBUG"}

var messages = map[string][]string{
	"api":    {"request received", "request processed", "authentication failed", "rate limit exceeded", "invalid input"},
	"db":     {"connection established", "query executed", "connection pool full", "deadlock detected", "slow query"},
	"cache":  {"item cached", "cache miss", "cache eviction", "TTL expired", "cache hit"},
	"worker": {"job started", "job completed", "job failed", "retrying job", "job cancelled"},
}

func generateLogs(ctx context.Context, source string, agg *Aggregator) {
	msgs := messages[source]
	ticker := time.NewTicker(time.Duration(100+rand.IntN(400)) * time.Millisecond)
	defer ticker.Stop()

	for {
		select {
		case <-ctx.Done():
			log.Printf("Source %s shutting down", source)
			return
		case <-ticker.C:
			level := levels[rand.IntN(len(levels))]
			msg := msgs[rand.IntN(len(msgs))]
			agg.Add(LogEntry{
				Source:    source,
				Level:     level,
				Message:   msg,
				Timestamp: time.Now(),
			})
		}
	}
}

func main() {
	agg := NewAggregator()

	ctx, cancel := context.WithCancel(context.Background())
	defer cancel()

	sources := []string{"api", "db", "cache", "worker"}
	for _, s := range sources {
		go generateLogs(ctx, s, agg)
	}

	mux := http.NewServeMux()

	mux.HandleFunc("GET /logs", func(w http.ResponseWriter, r *http.Request) {
		source := r.URL.Query().Get("source")
		level := r.URL.Query().Get("level")
		entries := agg.Get(source, level)
		if entries == nil {
			entries = []LogEntry{}
		}
		w.Header().Set("Content-Type", "application/json")
		json.NewEncoder(w).Encode(entries)
	})

	mux.HandleFunc("GET /sources", func(w http.ResponseWriter, r *http.Request) {
		srcs := agg.Sources()
		if srcs == nil {
			srcs = []string{}
		}
		w.Header().Set("Content-Type", "application/json")
		json.NewEncoder(w).Encode(srcs)
	})

	mux.HandleFunc("GET /stats", func(w http.ResponseWriter, r *http.Request) {
		stats := map[string]any{
			"total_entries": agg.Len(),
			"sources":       agg.Sources(),
		}
		w.Header().Set("Content-Type", "application/json")
		json.NewEncoder(w).Encode(stats)
	})

	server := &http.Server{
		Addr:    ":8080",
		Handler: mux,
	}

	sigCh := make(chan os.Signal, 1)
	signal.Notify(sigCh, syscall.SIGINT, syscall.SIGTERM)

	go func() {
		<-sigCh
		log.Println("Shutting down...")
		cancel()
		shutdownCtx, shutdownCancel := context.WithTimeout(context.Background(), 5*time.Second)
		defer shutdownCancel()
		server.Shutdown(shutdownCtx)
	}()

	log.Println("Log aggregator starting on :8080")
	if err := server.ListenAndServe(); err != nil && err != http.ErrServerClosed {
		log.Fatal(err)
	}
}
