# Module 03: Errors Are Values

## The Core Difference: No Try/Catch

In C#, errors are **exceptions** — they unwind the stack via `throw` and are caught with `try/catch`. In Go, errors are **values** — they are returned from functions like any other value.

```go
// Go: error as return value
f, err := os.Open("file.txt")
if err != nil {
    return fmt.Errorf("open failed: %w", err)
}
defer f.Close()
```

```csharp
// C#: exception
try {
    using var f = File.OpenRead("file.txt");
    // ...
} catch (IOException ex) {
    throw new InvalidOperationException("open failed", ex);
}
```

This is the single most important Go idiom you'll write hundreds of times per day: `if err != nil`.

## The `(result, error)` Return Pattern

Functions that can fail return `(value, error)` as the last return values:

```go
func CopyFile(src, dst string) (int64, error) {
    r, err := os.Open(src)
    if err != nil {
        return 0, fmt.Errorf("open %s: %w", src, err)
    }
    defer r.Close()

    w, err := os.Create(dst)
    if err != nil {
        return 0, fmt.Errorf("create %s: %w", dst, err)
    }
    defer w.Close()

    return io.Copy(w, r)
}
```

The caller **must** check the error. There's no way to ignore it silently (short of `_`). This makes error paths visible and explicit.

## Sentinel Errors

Go uses sentinel errors (like C# uses specific exception types):

```go
var ErrNotFound = errors.New("not found")

func GetTask(id int) (Task, error) {
    // ...
    return Task{}, ErrNotFound
}

// Caller:
task, err := GetTask(42)
if errors.Is(err, ErrNotFound) {
    fmt.Println("Task not found, creating...")
}
```

In C#:

```csharp
public class NotFoundException : Exception { }

try {
    var task = GetTask(42);
} catch (NotFoundException) {
    Console.WriteLine("Task not found, creating...");
}
```

## Error Wrapping with `%w`

Go 1.13 introduced error wrapping with `fmt.Errorf` and `%w`:

```go
if err != nil {
    return fmt.Errorf("reading config: %w", err)
}
```

Later, `errors.Is()` unwraps the chain:

```go
if errors.Is(err, os.ErrNotExist) {
    // matches even if wrapped multiple levels deep
}
```

`errors.As()` works like C# `is` pattern matching:

```go
var pathErr *os.PathError
if errors.As(err, &pathErr) {
    fmt.Println("Path:", pathErr.Path)
}
```

Since Go 1.26, `errors.AsType` is the type-safe form of `errors.As`. It needs no pointer variable:

```go
if pathErr, ok := errors.AsType[*os.PathError](err); ok {
    fmt.Println("Path:", pathErr.Path)
}
```

The release notes say it is faster than `errors.As` and, in most cases, easier to use.

C# equivalent:

```csharp
if (ex is PathError pathErr) {
    Console.WriteLine($"Path: {pathErr.Path}");
}
```

## `defer` vs `finally`

Go's `defer` schedules a function call to run when the enclosing function returns:

```go
f, err := os.Open("file.txt")
if err != nil {
    return err
}
defer f.Close()  // runs when function returns, even on panic
```

This is Go's replacement for `finally` and `using`:

```csharp
// C#: using statement
using var f = File.OpenRead("file.txt");
// auto-disposed

// C#: finally block
try { ... } finally { f.Close(); }
```

Deferred calls are executed in LIFO order. They can also modify named return values.

## `panic` and `recover`

Go has `panic` (like `throw`) but it's reserved for truly unexpected situations — programmer bugs, not normal error handling:

```go
func must(err error) {
    if err != nil {
        panic(err)
    }
}
```

`recover` catches a panic (like `catch`):

```go
defer func() {
    if r := recover(); r != nil {
        fmt.Println("Recovered:", r)
    }
}()
```

**Rule of thumb:** Don't use panic for normal errors. That's what `(result, error)` is for. Panic is for bugs that should never happen (nil dereference, index out of bounds).

## Exercises

1. Write a function that reads a file and returns `(string, error)`
2. Create a sentinel error `ErrInvalidInput` and use `errors.Is`
3. Wrap an error with context using `fmt.Errorf("context: %w", err)`
4. Use `errors.As` or `errors.AsType` to extract a custom error type
5. Implement `defer` for cleanup in a file-copy function
6. Complete the `cp` implementation in `project/cp.go`
7. Create a `SafeDivide` function that recovers from division by zero

## Sources

- https://go.dev/doc/go1.26 - `errors.AsType`, a generic and type-safe version of `errors.As` (checked 2026-12-16)
