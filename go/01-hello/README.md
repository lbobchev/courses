# Module 01: Hello Go

## Overview

Go is a compiled, statically-typed language designed at Google for systems programming, cloud services, and CLI tools. For a C# developer, Go feels familiar yet deliberately minimal. This module covers the absolute essentials: tooling, project structure, syntax differences, and the Go philosophy.

## Tooling: `go mod init`, `go run`, `go build`

In C#, you create a project with `dotnet new console` and run with `dotnet run`. Go is simpler:

| C# | Go |
|---|---|
| `dotnet new console` | `go mod init <module-name>` |
| `dotnet run` | `go run .` |
| `dotnet build` | `go build` |
| `dotnet run -- <args>` | `go run . -- <args>` (or just `go run . <args>`) |

`go mod init` creates a `go.mod` file (like `.csproj` but minimal — just module name and Go version). No solution files, no project GUIDs. Every folder is essentially a project.

`go build` produces a single static binary — no runtime required. No .NET runtime, no DLLs to ship. Just one binary.

## No Classes — Structs + Methods

Go has no classes, no inheritance, no polymorphism via subtyping. Instead, Go has **structs** and you attach **methods** externally:

```go
type Task struct {
    ID          int
    Description string
    Done        bool
}

// Method attached externally — note the receiver (t *Task)
func (t *Task) MarkDone() {
    t.Done = true
}
```

In C#:

```csharp
class Task {
    public int Id { get; set; }
    public string Description { get; set; }
    public bool Done { get; set; }

    public void MarkDone() => Done = true;
}
```

Key differences:
- No `class` keyword — only `type` + `struct`
- Methods are defined **outside** the struct body
- The receiver (`t *Task`) is explicit — like an extension method in C# but fundamental
- Pointer receiver (`*Task`) vs value receiver (`Task`) determines whether you can mutate

## Syntax: No Semicolons, No Parentheses

Go eliminates ceremony:

| C# | Go |
|---|---|
| `if (x > 0) { ... }` | `if x > 0 { ... }` |
| `for (int i = 0; i < n; i++)` | `for i := 0; i < n; i++` or `for i := range n` |
| `while (true)` | `for { ... }` |
| `foreach (var t in tasks)` | `for _, t := range tasks` |
| `int x = 5;` | `x := 5` or `var x int = 5` |
| `var y = "hello";` | `y := "hello"` |

The braces `{` must be on the same line as the control structure — `if x {` not `if x\n{`.

Since Go 1.22, `for i := range n` counts from 0 to n-1. Use it when you only need the counter. Also since Go 1.22, each iteration has its own
copy of the loop variable. A closure that a goroutine runs in the loop body sees the value of its own iteration.

## `:=` vs `var`

Go has two declaration forms:
- `x := 5` — short declaration, type inferred (inside functions only)
- `var x int = 5` — full declaration
- `var x = 5` — type inferred

In C#, `var x = 5` is the default. In Go, `:=` is the idiomatic choice inside functions. Use `var` for zero-value declarations: `var x int` (x = 0).

## `fmt` Package vs `Console`

| C# | Go |
|---|---|
| `Console.WriteLine("hello")` | `fmt.Println("hello")` |
| `Console.Write("hello")` | `fmt.Print("hello")` |
| `string.Format("x = {0}", x)` | `fmt.Sprintf("x = %d", x)` |
| `int.Parse(s)` | `strconv.Atoi(s)` |

`fmt.Printf` uses `%d`, `%s`, `%v`, `%+v` format verbs — no `{0}` placeholders.

## `go fmt` — Non-Negotiable

Go ships with `go fmt` which reformats your code to the canonical style. There's no debate about brace placement, indentation, or spacing. Run it before every commit:

```bash
go fmt ./...
```

In C#, there's editorconfig and analyzers but no single canonical formatter. Go's approach is: just run `go fmt` and stop thinking about formatting.

## The Go Philosophy

1. **Simplicity over cleverness** — one way to do things
2. **Explicitness** — errors are returned, not thrown
3. **Composition over inheritance** — no classes, just interfaces
4. **Convention over configuration** — `go fmt`, standard project layout
5. **Minimalism** — no generics (until 1.18), no exceptions, no ternary operator

## Exercises

1. Run `go mod init todo` then write a "Hello, Go" program
2. Create a `Person` struct with `Name` and `Age`, attach a `Greet()` method
3. Use `os.Args` to read command-line arguments
4. Convert a Celsius→Fahrenheit converter from C# to Go
5. Build and run the todo app in `project/todo.go`
6. Run `go fmt ./...` on your code
7. Compare binary sizes: build your todo app and compare with a .NET self-contained publish

## Sources

- https://go.dev/doc/go1.22 - `for i := range n` and the loop variable that is new for each iteration (Go 1.22) (checked 2026-12-16)
