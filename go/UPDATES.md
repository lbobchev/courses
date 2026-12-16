# Updates for the Go course

Target: Go 1.27 (released August 2026; the release notes page confirms the month). Date of this update: 2026-12-16. The code ran with
Go 1.27.5 in the `golang:1.27` Docker image.

| Module | Change | Why | Source (URL) |
|---|---|---|---|
| All | `go.mod`: `go 1.22` to `go 1.27` | Target version | https://go.dev/doc/go1.27 |
| `README.md` | Quick Start: no `go mod init`; run `go run ./project` or `go run ./solution`; add "Tested with" | `go.mod` already exists, so `go mod init` fails | https://go.dev/doc/go1.27 |
| 01-hello | Add `for i := range n` and the note on the loop variable per iteration | Idiom since Go 1.22; the 3-clause loop stays in the table | https://go.dev/doc/go1.22 |
| 03-errors | Add `errors.AsType[T]` next to `errors.As` | Type-safe form, new in Go 1.26 | https://go.dev/doc/go1.26 |
| 04-interfaces | Comment on `any`; new subsection on iterators and generic methods | Range over function (Go 1.23); generic methods (Go 1.27) | https://go.dev/doc/go1.23 , https://go.dev/doc/go1.27 |
| 05-goroutines | `for i := range 10`; notes on the `goroutineleak` profile and `testing/synctest`; solution closure no longer takes a parameter | Go 1.22 loop variable; Go 1.27 profile; Go 1.25 package | https://go.dev/doc/go1.27 , https://go.dev/doc/go1.25 |
| 05-goroutines (solution) | `go func(url string){...}(u)` to `go func(){...}()` | Each iteration has its own `u` since Go 1.22 | https://go.dev/doc/go1.22 |
| 06-concurrency | `wg.Go` as the main form, long form shown one time; `range 10` | `sync.WaitGroup.Go` is new in Go 1.25 | https://go.dev/doc/go1.25 |
| 06-concurrency (starter and solution) | `worker` no longer takes `*sync.WaitGroup`; `main` calls `wg.Go` | Same reason | https://go.dev/doc/go1.25 |
| 07-http | New sections on `http.CrossOriginProtection` and `encoding/json/v2` status; code stays on `encoding/json` | Go 1.25 feature; in Go 1.27 `encoding/json` uses v2 and the v1 API stays supported | https://go.dev/doc/go1.25 , https://go.dev/doc/go1.27 |
| 07-http (solution) | `interface{}` to `any` | `any` is the short name of `interface{}` (since Go 1.18; not confirmed on a release page in this check) | https://go.dev/doc/go1.18 |
| 08-final (solution) | `math/rand` to `math/rand/v2` (`rand.IntN`); `map[string]interface{}` to `map[string]any` | Current random package; no `rand.Seed` is used | https://go.dev/doc/go1.27 |

Not changed: `slog` (the code uses `log` for short messages), `min`/`max`/`clear`, `slices`/`maps`/`cmp` (no place where the modules need them).
`go fix -diff` and `go vet` report nothing on the solutions.

## Verification

Commands ran on a copy of the course in a `golang:1.27` container (Go 1.27.5).

- `go build ./...` and `go vet ./solution/...` in each module: no output for the solutions. `gofmt -l .`: no output.
- `go fix -diff ./solution/...` in each module: no output.
- `go run ./solution ...` with sample input ran for 01 to 06 (todo `list`, `config.json`, file copy, shapes, URL checker with a closed port, worker pool, rate limiter).
- 07 and 08: the built solutions started, and `GET /api/todos` returned `[]`, and `GET /stats` returned `{"sources":[...],"total_entries":30}`.
- Starters (`project/`) do not build. They import packages that the `TODO` tasks use later, and some refer to types that the learner defines. This is the design of the course. It was not changed.
