# Module 05: Goroutines & Channels

## Goroutines: `go f()` vs `Task.Run()`

In C#, concurrent execution starts with `Task.Run()`:

```csharp
Task.Run(() => DoWork());
await Task.WhenAll(task1, task2);
```

In Go, you use `go`:

```go
go DoWork()
```

A **goroutine** is a lightweight thread managed by the Go runtime. Goroutines are multiplexed onto OS threads — thousands of goroutines can run on a single thread.

| Feature | C# Task | Go Goroutine |
|---|---|---|
| Stack size | ~1 MB | ~2 KB (grows as needed) |
| Creation | `new Task(...)` / `Task.Run(...)` | `go f()` |
| Communication | `Task<T>` return values | Channels |
| Coordination | `Task.WhenAll` | `sync.WaitGroup` |
| Cancellation | `CancellationToken` | `context.Context` |

Goroutines are cheaper than C# tasks. You can start hundreds of thousands without issue.

## Channels

Channels are Go's built-in mechanism for communication between goroutines — the concurrent equivalent of `BlockingCollection<T>` or `Channel<T>` in C#:

```go
ch := make(chan int)       // unbuffered channel
ch := make(chan int, 10)   // buffered channel

ch <- 42                   // send
v := <-ch                  // receive
```

### Unbuffered Channels

An unbuffered channel **blocks the sender** until a receiver is ready, and **blocks the receiver** until a sender sends. This creates a synchronization point — both goroutines must be ready.

### Buffered Channels

A buffered channel has capacity. The sender blocks only when the buffer is full. The receiver blocks only when the buffer is empty.

```go
ch := make(chan int, 3)
ch <- 1  // doesn't block (buffer has space)
ch <- 2  // doesn't block
ch <- 3  // doesn't block
ch <- 4  // blocks until someone receives
```

## `range` over Channel vs `IAsyncEnumerable`

In C# 8+, you can iterate over async sequences:

```csharp
await foreach (var item in GetAsyncSequence()) { ... }
```

In Go, `range` over a channel receives values until the channel is closed:

```go
for v := range ch {
    fmt.Println(v)
}
```

This loop automatically stops when the channel is closed.

## `select` Statement

`select` is like `switch` but for channel operations:

```go
select {
case v := <-ch1:
    fmt.Println("received from ch1:", v)
case ch2 <- 42:
    fmt.Println("sent to ch2")
case <-time.After(1 * time.Second):
    fmt.Println("timeout")
default:
    fmt.Println("no channel ready")
}
```

This is unique to Go — there's no direct C# equivalent. It's like having `await Task.WhenAny` with different channel operations.

## `close(ch)` and the Receive Pattern

Closing a channel signals that no more values will be sent:

```go
close(ch)

// Receive with ok check:
v, ok := <-ch
if !ok {
    fmt.Println("channel closed")
}
```

The "comma ok" pattern works for channels too. When a channel is closed and empty, receives return the zero value with `ok=false`.

## The Producer-Consumer Pattern

```go
func producer(out chan<- int) {
    for i := range 10 {
        out <- i
    }
    close(out)
}

func consumer(in <-chan int) {
    for v := range in {
        fmt.Println(v)
    }
}

func main() {
    ch := make(chan int, 5)
    go producer(ch)
    consumer(ch)
}
```

Note the directional channels: `chan<-` (send-only) and `<-chan` (receive-only). These are compile-time guarantees.

## Find Leaked Goroutines (Go 1.27)

A leaked goroutine blocks on a channel, a mutex, or another primitive, and nothing can ever unblock it. The Go 1.27 runtime has a
`goroutineleak` profile for this. Read it from `runtime/pprof` or from the `/debug/pprof/goroutineleak` endpoint of `net/http/pprof`.
The runtime can miss a leak when the primitive is reachable from a global variable or from a runnable goroutine.

## Test Time-Based Code (Go 1.25)

The `testing/synctest` package runs a test in a bubble with a fake clock. `synctest.Test` starts the bubble. `synctest.Wait` blocks
until every goroutine in the bubble is blocked. A `time.Sleep` of one hour in the bubble ends at once.

## Exercises

1. Start a goroutine that prints "hello" and wait for it (hint: `fmt.Scanln` or `sync.WaitGroup`)
2. Create an unbuffered channel, send from one goroutine, receive from another
3. Create a buffered channel and demonstrate blocking behavior
4. Use `select` to read from two channels simultaneously
5. Use `range` over a channel
6. Complete the URL size checker in `project/urlchecker.go`
7. Implement a fan-out pattern: one producer, three consumers

## Sources

- https://go.dev/doc/go1.22 - `for i := range n` (checked 2026-12-16)
- https://go.dev/doc/go1.27 - the `goroutineleak` profile is generally available; its limits (checked 2026-12-16)
- https://go.dev/doc/go1.25 - `testing/synctest` is generally available (checked 2026-12-16)
