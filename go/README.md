# Go for C# Engineers — Learn-by-Doing

A progressive, project-based Go curriculum for experienced C# developers. 8 modules, each containing theory with C# comparisons, starter code with TODOs, and complete solutions.

## Modules

| # | Module | Project | Key C# Contrast |
|---|--------|---------|-----------------|
| 1 | **Hello Go** | CLI todo app | `go run` vs `dotnet`, no classes, `:=` syntax |
| 2 | **Types & Zero Values** | JSON config parser | No null (zero values), no implicit conversions |
| 3 | **Errors Are Values** | `cp` file copy clone | No try/catch, `if err != nil`, `defer` = `finally` |
| 4 | **Interfaces** | Plugin shape calculator | Structural vs nominal typing, `io.Reader` |
| 5 | **Goroutines & Channels** | Concurrent URL checker | `go f()` vs `Task.Run()`, channels vs collections |
| 6 | **Concurrency Patterns** | Worker pool + rate limiter | `WaitGroup` vs `Task.WhenAll`, `Context` vs `CancellationToken` |
| 7 | **HTTP & JSON** | REST API todo backend | `net/http` vs ASP.NET Core, struct tags |
| 8 | **Final** | Concurrent log aggregator | Goroutines + channels + HTTP + context combined |

## Quick Start

Install Go 1.27 or newer. Each module has its own `go.mod` file, so do not run `go mod init` again.

```bash
cd 01-hello
go run ./project
```

The `project/` folders are starters with `TODO` tasks. Their code does not build until you finish the tasks. To run a finished
example, use the solution:

```bash
cd 01-hello
go run ./solution list
```

Tested with: Go 1.27.5 (the `golang:1.27` Docker image), 2026-12-16. See `UPDATES.md` for the list of changes.
