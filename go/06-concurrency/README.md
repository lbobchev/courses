# Module 06: Concurrency Patterns

## `sync.WaitGroup` vs `Task.WhenAll`

In C#, you await multiple tasks:

```csharp
await Task.WhenAll(task1, task2, task3);
```

In Go, `sync.WaitGroup` tracks running goroutines:

```go
var wg sync.WaitGroup

for i := range 5 {
    wg.Go(func() {
        doWork(i)
    })
}

wg.Wait()  // blocks until all functions return
```

Since Go 1.25, `wg.Go` calls `Add(1)`, starts the goroutine, and calls `Done` when the function returns. Before Go 1.25, you wrote
the three steps yourself:

```go
for i := range 5 {
    wg.Add(1)
    go func() {
        defer wg.Done()
        doWork(i)
    }()
}
```

Pattern for the long form: `Add` before you start the goroutine, `Done` (usually deferred) inside, `Wait` outside. Use `wg.Go` in new code.
Each iteration has its own `i` since Go 1.22, so the closure needs no parameter.

## `sync.Mutex` vs `lock`

C#:

```csharp
private readonly object _lock = new();
lock (_lock) { counter++; }
```

Go:

```go
var mu sync.Mutex
mu.Lock()
counter++
mu.Unlock()

// Or with defer:
mu.Lock()
defer mu.Unlock()
```

Go's `sync.RWMutex` differentiates read vs write locks:

```go
var mu sync.RWMutex
mu.RLock()  // multiple concurrent readers allowed
// read...
mu.RUnlock()

mu.Lock()   // exclusive write lock
// write...
mu.Unlock()
```

## `context.Context` vs `CancellationToken`

C#'s `CancellationToken` propagates cancellation signals. Go's `context.Context` does that and more — it carries deadlines, timeouts, and request-scoped values:

```go
ctx, cancel := context.WithTimeout(context.Background(), 5*time.Second)
defer cancel()

select {
case result := <-doWork(ctx):
    fmt.Println(result)
case <-ctx.Done():
    fmt.Println("cancelled:", ctx.Err())
}
```

Context is the first parameter of any function that might block or need cancellation:

```go
func DoSomething(ctx context.Context, arg string) error {
    select {
    case <-ctx.Done():
        return ctx.Err()
    case <-time.After(1 * time.Second):
        // do work
    }
    return nil
}
```

## Worker Pool Pattern

A worker pool limits concurrency and distributes work:

```go
jobs := make(chan Job, 100)
results := make(chan Result, 100)

// Start workers
var wg sync.WaitGroup
for w := 1; w <= 3; w++ {
    wg.Go(func() { worker(w, jobs, results) })
}

// Send jobs
for j := 1; j <= 20; j++ {
    jobs <- Job{ID: j}
}
close(jobs)

// Wait for all workers to finish
wg.Wait()
close(results)

// Collect results
for r := range results {
    fmt.Println(r)
}
```

This is the Go equivalent of a producer-consumer queue in C#.

## Rate Limiting with `time.Ticker`

```go
ticker := time.NewTicker(time.Second / 3) // 3 operations per second
for i := range 10 {
    <-ticker.C
    doOperation(i)
}
ticker.Stop()
```

## `errgroup` for Structured Concurrency

The `golang.org/x/sync/errgroup` package provides structured concurrency with error propagation:

```go
g, ctx := errgroup.WithContext(ctx)

for _, url := range urls {
    url := url  // capture
    g.Go(func() error {
        return fetchURL(ctx, url)
    })
}

if err := g.Wait(); err != nil {
    log.Fatal(err)
}
```

This is like `Task.WhenAll` but with automatic context cancellation on first error.

## Race Detection: `go test -race`

Go has a built-in race detector:

```bash
go test -race ./...
go run -race main.go
```

This instruments your code to detect data races at runtime. If two goroutines access the same variable without synchronization (at least one write), the detector reports it. This is like C#'s `-race` flag but built into the toolchain.

## Exercises

1. Use `sync.WaitGroup` to wait for 10 goroutines
2. Use `sync.Mutex` to safely increment a counter from multiple goroutines
3. Use `context.WithTimeout` to cancel a long-running operation
4. Build a worker pool from `project/workerpool/main.go`
5. Build a rate limiter from `project/ratelimiter/main.go`
6. Run with `-race` flag to verify no data races
7. Replace manual WaitGroup+channel with `errgroup`

## Sources

- https://go.dev/doc/go1.25 - `sync.WaitGroup.Go` (checked 2026-12-16)
- https://go.dev/doc/go1.22 - `for i := range n` and a new loop variable for each iteration (checked 2026-12-16)
