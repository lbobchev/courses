# Secure Go and Rust: Races, Paths, Tokens, Integers, and `unsafe`

> **Level:** Intermediate · **Time:** 5-6 hours · **Tested with:** Go 1.24.4 and Go 1.27.5 (`go 1.24` in `go.mod`); Rust is a reading section with no code to build

This lab is for authorized, local use only.

## What you will build

You get a small Go library for a file service. It has five weaknesses. Each weakness belongs to a class that Go code often has:

- A path traversal in the file store.
- A data race in a request counter.
- A predictable token generator.
- Integer conversions that wrap silently.
- An HTML page that uses a text template.

Tests attack each part. They use `../` paths, symbolic links that point outside the folder, a file that is too large, 50 goroutines, a fixed random source, out-of-range numbers, and markup in a title. You fix the code until all tests pass, with the Go race detector on.

The Rust part of this module is for reading. It explains what `unsafe` permits, how integer overflow works, and how to audit crates.

## What you will learn

- Contain file access with `os.Root`, and explain what it does and does not protect.
- Find and fix a data race, and run the race detector.
- Create unpredictable tokens with `crypto/rand`, and test code that uses a random source.
- Convert and add integers with explicit range checks.
- Use `html/template` for contextual output encoding.
- Scan code and dependencies with `go vet` and `govulncheck`.
- Explain what `unsafe` means in Go and in Rust, and read a RustSec advisory.

## Before you start

Prerequisites (skills):

- You can write Go functions, structs, methods, and tests with `testing`.
- You know what a goroutine and a `sync.WaitGroup` are.
- You can read a Makefile.

Setup:

1. Install Go 1.24 or newer. The `go.mod` file says `go 1.24`. The code builds with Go 1.24 and Go 1.27.
2. For the race detector, you need `gcc` and `CGO_ENABLED=1`. Without them, `make test` prints `NOT RUN: the race detector needs cgo and a C compiler` and runs the tests without `-race`.
3. Open a terminal in the `project` folder or the `solution` folder.

```sh
cd project        # or: cd solution
make test         # go test -race -v, then "N passed, M failed"
make clean
```

The module has no third-party dependencies. The tool `govulncheck` is optional (section 8).

## 1. The threat model for Go services

Go is a memory-safe language. A normal Go program has no buffer overflow and no use after free. Other classes of bugs remain: logic and input errors (path traversal, injection), data races, weak cryptography (`math/rand` for a token), silent integer wrap, vulnerable dependencies, and code that uses `unsafe` or cgo.

A data race is also a memory-safety problem in Go. A race on a slice, a string, or an interface value can break the internal structure of the value. The result can be a crash or a wrong memory access.

## 2. Standards map

| Item | Name | Where this module covers it |
|---|---|---|
| OWASP Top 10:2025 A01 | Broken Access Control (includes path traversal) | Section 3, task 1 |
| OWASP Top 10:2025 A04 | Cryptographic Failures | Section 5, task 3 |
| OWASP Top 10:2025 A05 | Injection (XSS) | Section 7, task 5 |
| OWASP Top 10:2025 A03 | Software Supply Chain Failures | Section 8 |
| CWE-22 | Path Traversal | Section 3 |
| CWE-362 | Race Condition (concurrent execution with shared resource) | Section 4 |
| CWE-338 | Use of a Cryptographically Weak PRNG | Section 5 |
| CWE-190 | Integer Overflow or Wraparound | Section 6 |
| CWE-79 | Cross-site Scripting | Section 7 |
| CWE-787 and CWE-416 | Out-of-bounds Write, Use After Free (memory classes) | Section 9 (`unsafe`), Section 10 (Rust) |
| NIST SP 800-218 (SSDF) | Secure Software Development Framework | Section 8 (vulnerability scanning in CI) |
| CISA / NSA memory safety guidance | Memory-safe languages | Sections 1, 9, 10 |

The CWE ids and the OWASP category names come from the author's knowledge of the lists. They were not re-read for this module. Check the current lists before you cite them.

## 3. Path traversal and `os.Root`

A path traversal (CWE-22) lets a user reach files outside a folder. The input `../../etc/passwd` is the classic case. A symbolic link inside the folder that points outside is the second case.

The weak code joins the folder and the user name:

```go
func (s *Store) Read(name string) ([]byte, error) {
	return os.ReadFile(filepath.Join(s.dir, name))
}
```

`filepath.Join` cleans the path but does not stop `..` at the top. It does not look at symbolic links.

Go 1.24 added `os.Root`. A `Root` is a handle on a directory. Each operation on the `Root` takes a name relative to the directory. The operation fails if the name would escape the directory. This includes escape with `..` and escape through a symbolic link.

```go
root, err := os.OpenRoot(dir)
if err != nil {
	return err
}
defer root.Close()

f, err := root.Open(name)    // fails for "../x", "/abs", and a link to outside
```

The main methods are `Open`, `Create`, `OpenFile`, `Mkdir`, `Remove`, `Stat`, `Lstat`, and `OpenRoot` (for a subfolder). The function `os.OpenInRoot(dir, name)` does one open without a handle that you must close.

Know the limits, from the Go blog:

- `Root` does not stop traversal through mount points, for example Linux bind mounts, because creating them needs root rights.
- It cannot create symbolic links or rename files (in the version that the post describes).
- Paths with many components or many `..` can be slow.
- It is not for command-line tools that write to a path that the user picked on purpose. That path is not untrusted.
- On the platform `GOOS=js`, symbolic link checks can race.

`os.Root` uses the `openat` family of system calls on Unix. The check and the open are one step. This avoids the time-of-check to time-of-use race (TOCTOU) that a `filepath.EvalSymlinks` followed by `os.Open` has.

### Limit the size

A file service must also limit the size. A very large file uses all memory.

```go
data, err := io.ReadAll(io.LimitReader(f, MaxFileSize+1))
if len(data) > MaxFileSize {
	return nil, ErrTooLarge
}
```

Read one byte more than the limit. If you get it, the file is too large.

### Task 1

Change `Store` in `store.go` to hold an `*os.Root`. Write `OpenStore`, `Close`, `Read`, and `Write`. Return `ErrTooLarge` for data of more than `MaxFileSize` bytes. The tests build a temporary tree with links.

## 4. Data races and the race detector

A data race happens when two goroutines use the same variable at the same time and at least one use is a write. The result is undefined in practice: lost updates, torn values, and crashes.

```go
type Counter struct{ n int64 }

func (c *Counter) Increment() { c.n++ }   // read, add, write: three steps
```

Two goroutines can read the same value, add one, and write the same result. One update is lost.

### The race detector

Add `-race` to a go command:

```sh
go test -race ./...
go run -race main.go
go build -race ./cmd/server
```

Facts from the Go documentation:

- The detector finds only races on code paths that run. Good tests matter.
- A report starts with `WARNING: DATA RACE` and shows the stack of both accesses.
- It needs `cgo` and, on most systems, a C compiler.
- The cost is typically 5 to 10 times more memory and 2 to 20 times more time. Use it in tests and in staging, not in normal production.
- A test that triggers a race is marked as failed.

### Fixes

| Shared data | Fix |
|---|---|
| One number | `sync/atomic` (for example `atomic.Int64`) |
| A map or a group of fields | `sync.Mutex` or `sync.RWMutex` |
| Ownership passes between goroutines | A channel |

```go
type Counter struct {
	n atomic.Int64
}

func (c *Counter) Increment()   { c.n.Add(1) }
func (c *Counter) Value() int64 { return c.n.Load() }
```

A plain map that two goroutines write makes the Go runtime stop the program with `fatal error: concurrent map writes`. This is not a panic that you can recover from. Protect a shared map with a mutex.

Since Go 1.22, each iteration of a `for` loop has its own loop variable. The old race "the closure captures the loop variable" does not happen for modules with `go 1.22` or newer.

### Task 2

Make `Counter` in `counter.go` safe. The test starts 50 goroutines. Each goroutine calls `Increment` 200 times. The expected value is 10000. Run `make test` and read the race report of the starter.

## 5. Random numbers and tokens

A session token, a reset token, or an API key must be unpredictable. Use `crypto/rand`. The package `math/rand` is for simulations. Its output is predictable if an attacker learns the state. This weakness is CWE-338.

```go
import (
	"crypto/rand"
	"encoding/base64"
	"io"
)

func NewTokenFrom(r io.Reader) (string, error) {
	buf := make([]byte, 32)
	if _, err := io.ReadFull(r, buf); err != nil {
		return "", err
	}
	return base64.RawURLEncoding.EncodeToString(buf), nil
}

func NewToken() (string, error) { return NewTokenFrom(rand.Reader) }
```

Design notes:

- 32 bytes give 256 bits. This is more than enough. Use at least 128 bits.
- Use `io.ReadFull`. A short read must be an error.
- `base64.RawURLEncoding` gives 43 characters without `+`, `/`, or `=`. The token is safe in a URL and in a cookie.
- The function takes an `io.Reader`. A test passes a fixed reader and checks the exact result. A test cannot check randomness, but it can check that the code uses the bytes of its source.
- Store only a hash of a long-lived token on the server. Compare secrets with `crypto/subtle.ConstantTimeCompare`.

### Task 3

Write `NewTokenFrom` and `NewToken` in `token.go`. Remove `math/rand`. One test reads the source file and fails if it contains `math/rand`.

## 6. Integer conversions and overflow

Go integers wrap on overflow. No panic happens. A conversion between integer types keeps the low bits. A negative number that becomes `uint16` turns into a large number.

```go
n := 70000
x := uint16(n)       // 4464, with no error
```

This matters when the value is a size, a length, or an index. A wrapped size gives a buffer that is too small. In Go the bounds check usually turns this into a panic, but a wrong size can still bypass a limit check or a price check (CWE-190).

Check the range before you convert:

```go
func ToUint16(n int) (uint16, error) {
	if n < 0 || n > math.MaxUint16 {
		return 0, ErrOverflow
	}
	return uint16(n), nil
}

func AddSizes(a, b int) (int, error) {
	if a < 0 || b < 0 || a > math.MaxInt-b {
		return 0, ErrOverflow
	}
	return a + b, nil
}
```

Tips:

- Write the overflow test as a subtraction: `a > math.MaxInt-b`. The test `a+b < a` is also common, but it is easy to get wrong for signed numbers.
- The standard library has `strconv.ParseInt(s, 10, 32)` with a bit size. Use it for parsing. It reports a range error.

### Task 4

Write `ToUint16` and `AddSizes` in `convert.go`. Return `ErrOverflow` for out-of-range input.

## 7. Output encoding with `html/template`

The package `text/template` does not encode for HTML. The package `html/template` has the same API. It encodes each value for its context: element text, attribute, URL, JavaScript, and CSS.

```go
import "html/template"

var pageTemplate = template.Must(template.New("page").Parse(
	`<h1>{{.Title}}</h1><ul>{{range .Items}}<li><a href="/files/{{.}}">{{.}}</a></li>{{end}}</ul>`))
```

For the title `<script>alert(1)</script>`, the output is `&lt;script&gt;alert(1)&lt;/script&gt;`.

Rules:

- Parse templates once at start, with `template.Must`. Do not build template text from user input.
- Do not convert user data to `template.HTML`, `template.JS`, or `template.URL`. These types turn the encoding off.
- For SQL, use placeholders: `db.QueryContext(ctx, "SELECT ... WHERE id = ?", id)`.
- For commands, use `exec.Command(name, args...)` with separate arguments. Never use `sh -c` with user text.

### Task 5

Change the import in `page.go` to `html/template`. The test checks a script tag in the title and a broken attribute in an item.

## 8. Scanning code and dependencies

The Go security best practices page recommends these tools:

| Tool | Command | What it does |
|---|---|---|
| `govulncheck` | `govulncheck ./...` | Reads the Go vulnerability database. It reports only vulnerabilities that your code can reach. It can scan source and binaries. |
| `go vet` | `go vet ./...` | Finds suspicious code, such as a copied lock and wrong format strings. |
| Race detector | `go test -race ./...` | Finds data races at run time. |
| Fuzzing | `go test -fuzz=FuzzName` | Generates inputs. It finds crashes and logic errors in parsers. |

Install `govulncheck` with `go install golang.org/x/vuln/cmd/govulncheck@latest`. This needs network access. The module has a `make vuln` target that runs it.

Other habits:

- Use the latest minor release of your Go version. The Go team ships security fixes in point releases.
- Review each dependency update. An update can bring bugs or malicious code.
- Run `govulncheck` in CI with the `-json` or `-format sarif` output where your CI tool needs it. The `-format` values are not confirmed here.

## 9. `unsafe` and cgo in Go

The package `unsafe` lets code bypass the type system. It can convert a pointer to another type, do pointer arithmetic, and read the layout of a value. The compiler cannot check it. A wrong use gives memory corruption.

Rules for `unsafe`:

1. Avoid it. The standard library has safe functions for most needs.
2. Keep it in one small file with a safe public function around it.
3. Write tests for the edge cases. Run them with `-race` and with `-gcflags=all=-d=checkptr`. (The `checkptr` flag is not confirmed here.)
4. Review each use. Search for imports of `unsafe` and `import "C"` in your code and in your dependencies.

The package `reflect` and the `go:linkname` directive can also bypass the rules. Treat them with the same care.

## 10. Rust: what `unsafe` permits (reading section)

Rust has no code to build in this module. The facts help you review a Rust dependency or a Rust service.

### Safe Rust and `unsafe` Rust

Safe Rust has no use after free, no data race, and no out-of-bounds access in the safe subset. The compiler checks ownership and borrowing.

An `unsafe` block allows five extra actions (the "superpowers" of the Rust book):

1. Dereference a raw pointer.
2. Call an unsafe function or method.
3. Access or modify a mutable static variable.
4. Implement an unsafe trait.
5. Access the fields of a `union`.

`unsafe` does not turn off the borrow checker. It does not mean that the code is wrong. It means that the programmer must make sure that the memory use is valid.

```rust
let mut num = 5;
let r1 = &raw const num;
let r2 = &raw mut num;
unsafe {
    println!("r1 is: {}", *r1);
    println!("r2 is: {}", *r2);
}
```

Creating a raw pointer is safe. Reading through it is not.

Good practice from the book: keep each `unsafe` block as small as you can, and wrap it in a safe function. The tool Miri (`cargo +nightly miri run`) detects some undefined behavior at run time. It does not find everything.

For a review, count the `unsafe` blocks in a crate. Read each block. A crate with no `unsafe` and no `unsafe` dependencies is easier to trust. The `#![forbid(unsafe_code)]` attribute makes the compiler reject `unsafe` in a crate. The attribute name is the author's knowledge and is not confirmed here.

### Integer overflow in Rust

The Rust Reference says that arithmetic overflow is a programmer error:

| Build | Behavior on `a + b` overflow |
|---|---|
| Debug (with `debug_assert!` on) | The program panics. |
| Release | The implementation may panic or wrap (two's complement). The result is defined, but the overflow is still an error. |

Write the intent in code:

```rust
let x: i32 = i32::MAX;
let a = x.wrapping_add(1);        // wraps, in every build
let b = x.checked_add(1);         // None
let c = x.saturating_add(1);      // i32::MAX
let (d, overflowed) = x.overflowing_add(1);
```

Use `checked_*` for sizes and prices. Overflow is not undefined behavior in Rust, and it is not "unsafe". It is a logic bug that can lead to a security bug, as in Go.

### Auditing dependencies with RustSec

RustSec is the vulnerability database for Rust crates. The Rust Secure Code Working Group maintains it. It feeds the Open Source Vulnerabilities (OSV) format and the GitHub Advisory Database.

| Tool | Use |
|---|---|
| `cargo audit` | Reads `Cargo.lock` and reports crates with known advisories. It gives the advisory id and a fixed version. |
| `cargo deny` | Checks advisories, licenses, banned crates, and sources by a policy file. Its details are not confirmed here. |

```sh
cargo install cargo-audit
cargo audit
```

Run these tools in CI. Commit `Cargo.lock` for applications.

## 11. Go and Rust compared for security review

In Go, a data race in safe code is possible, integer overflow wraps silently, and `go test -race` finds races. In Rust, a data race in safe code is a compile error, overflow panics in debug builds, and Miri checks `unsafe` code. Both languages are memory safe by default and both have `unsafe` and a foreign function interface. For dependencies, use `govulncheck` in Go and `cargo audit` in Rust.

The CISA and NSA guidance names memory-safe languages as a main way to remove a large class of vulnerabilities. A memory-safe language does not remove logic bugs, such as the ones in this lab.

## Project tasks

1. `store.go`: use `os.Root` in `Store`, and limit the file size.
2. `counter.go`: make `Counter` safe for concurrent use.
3. `token.go`: write `NewTokenFrom` and `NewToken` with `crypto/rand`.
4. `convert.go`: write `ToUint16` and `AddSizes` with range checks.
5. `page.go`: use `html/template`.

## Run the tests

```sh
cd solution
make test      # expected last line: 15 passed, 0 failed
make clean
```

In `project`, the starter prints `4 passed, 11 failed`. The exit code is not 0 when a test fails.

The script `tools/run-tests.sh` runs `go test -race -count=1 -v ./...`. It counts the lines that start with `--- PASS:` and `--- FAIL:`. It prints `N passed, M failed`.

## Common mistakes

- You use `filepath.Join` and a prefix check. Symbolic links and `..` can still escape. Use `os.Root`.
- You add a mutex around the write but not around the read.
- You run the tests without `-race`. A race can pass many runs.
- You seed `math/rand` with the time and use it for a token.
- You convert with `int32(n)` and trust the result.
- You cast user data to `template.HTML` to "fix" a display problem.
- You run `govulncheck` once and never again. New advisories appear every week.

## Going further

- Add a fuzz test for `Store.Read` with names from the fuzzer. Check that no result lies outside the folder.
- Replace the atomic counter with a `map[string]int` and a `sync.RWMutex`. Add a test for it.
- Write a small HTTP handler that uses `Store`, with `http.MaxBytesReader` and timeouts on `http.Server`.

## Verification status

- `make test` in `solution/` with Go 1.24.4 and `-race`: `15 passed, 0 failed`.
- `make test` in `project/` with Go 1.24.4 and `-race`: `4 passed, 11 failed`. The race detector reports a `DATA RACE` in the counter.
- `diff` of `fileservice_test.go` in `project/` and `solution/`: no difference.
- `sh tools/run-tests.sh` on a copy of `solution/` in the `golang:1.27` image (Go 1.27.5), with `-race`: `15 passed, 0 failed`. `go vet ./...` is clean.
- `govulncheck`: NOT RUN: needs network access to install the tool and to read the vulnerability database.
- The Rust section: NOT RUN: needs `rustc` and `cargo`. The section has no code to build. The Rust snippets were not compiled.

## Sources

- https://go.dev/doc/security/best-practices : `govulncheck`, `go vet`, the race detector, fuzzing, update the Go version, `golang-announce`. (checked 2026-12-16)
- https://go.dev/blog/osroot : `os.Root` was added in Go 1.24; the methods; the protection against `..` and symbolic links; the limits (bind mounts, no symlink creation, performance). (checked 2026-12-16)
- https://go.dev/doc/articles/race_detector : `-race` usage, `WARNING: DATA RACE`, needs cgo, overhead of 5 to 10 times memory and 2 to 20 times time, only finds races on executed paths. (checked 2026-12-16)
- https://doc.rust-lang.org/book/ch20-01-unsafe-rust.html : the five `unsafe` superpowers, that `unsafe` does not turn off the borrow checker, small `unsafe` blocks, Miri. (checked 2026-12-16)
- https://doc.rust-lang.org/reference/behavior-not-considered-unsafe.html : integer overflow is an error, a panic in debug builds, may wrap in release builds, `wrapping_add`. (checked 2026-12-16)
- https://rustsec.org/ : RustSec is the advisory database of the Rust Secure Code Working Group; `cargo-audit` reads `Cargo.lock`. (checked 2026-12-16)
- Not confirmed (author's knowledge, not re-read): the OWASP and CWE ids in the standards map, `html/template` context rules, `go:linkname`, `checkptr`, `gosec` rules, `cargo deny` features, `#![forbid(unsafe_code)]`, the Go loop variable change of Go 1.22, the CISA and NSA memory safety statement.

Content without a source is the author's own design.
