# Module 04: Interfaces (Implicit/Structural)

## No `implements` Keyword

In C#, a type explicitly declares it implements an interface:

```csharp
interface IShape { double Area(); }
class Circle : IShape { public double Area() => ...; }
```

In Go, there is **no `implements` keyword**. A type satisfies an interface **implicitly** if it has the required methods:

```go
type Shape interface {
    Area() float64
}

type Circle struct{ Radius float64 }

func (c Circle) Area() float64 {
    return math.Pi * c.Radius * c.Radius
}
```

`Circle` satisfies `Shape` automatically. No declaration needed. This is **structural typing** — if it walks like a duck and quacks like a duck, it's a `Shape`.

## The Canonical Example: `io.Reader` / `io.Writer`

The most important interfaces in Go are in the `io` package:

```go
type Reader interface {
    Read(p []byte) (n int, err error)
}

type Writer interface {
    Write(p []byte) (n int, err error)
}
```

Any type with a `Read([]byte) (int, error)` method is an `io.Reader`. This includes files (`os.File`), network connections (`net.Conn`), HTTP response bodies, compressors, encryptors, and more.

This is fundamentally different from C#, where `Stream` is a base class and `FileStream` inherits from it. Go uses interface satisfaction — `os.File` doesn't inherit anything, it just happens to have `Read` and `Write` methods.

```go
// Any io.Reader works:
func ProcessData(r io.Reader) error {
    data, err := io.ReadAll(r)
    // ...
}

// Works with files, HTTP bodies, buffers:
ProcessData(os.Stdin)
ProcessData(httpResp.Body)
ProcessData(strings.NewReader("hello"))
```

In C#, you'd need `Stream` or a common base. In Go, any type that has `Read(p []byte) (int, error)` is an `io.Reader`.

## Interface Composition

Go interfaces can embed other interfaces:

```go
type ReadWriter interface {
    Reader
    Writer
}
```

This is equivalent to:

```go
type ReadWriter interface {
    Read(p []byte) (n int, err error)
    Write(p []byte) (n int, err error)
}
```

C# 8+ has similar with `IShape : ICalculations` but it's inheritance rather than composition. Go's approach is purely method-set merging.

## Empty Interface: `any`

Go's empty interface has no methods, so every type satisfies it:

```go
var v any  // same type as interface{}
v = 42
v = "hello"
v = Circle{Radius: 5}
```

This is the C# equivalent of `object`. To get the concrete type back, use a **type assertion**:

```go
n, ok := v.(int)  // "comma ok" pattern
if ok {
    fmt.Println(n + 1)
}

switch v := v.(type) {  // type switch
case int:
    fmt.Println("int:", v)
case string:
    fmt.Println("string:", v)
default:
    fmt.Println("unknown")
}
```

C# equivalent:

```csharp
if (v is int n) { Console.WriteLine(n + 1); }
switch (v) {
    case int n: ... break;
    case string s: ... break;
}
```

## Compile-Time Interface Check

To ensure a type satisfies an interface at compile time (like C#'s explicit `: IInterface`), use a **blank identifier assignment**:

```go
var _ Shape = (*Circle)(nil)
var _ Shape = Circle{}     // for value receiver
```

This compiles to nothing (zero runtime cost) but fails at compile time if `Circle` doesn't implement `Shape`. It's the Go equivalent of C#'s explicit interface declaration.

## Generic Methods and Iterators

Go 1.23 added range over function. A function of type `iter.Seq[V]` works as the source of a `for ... range` loop:

```go
func Evens(limit int) iter.Seq[int] {
    return func(yield func(int) bool) {
        for i := 0; i < limit; i += 2 {
            if !yield(i) {
                return
            }
        }
    }
}

for v := range Evens(10) {
    fmt.Println(v)
}
```

Go 1.27 added generic methods. A method declaration can have its own type parameters:

```go
type Box struct{ items []any }

func (b *Box) Count[T any]() int {
    n := 0
    for _, it := range b.items {
        if _, ok := it.(T); ok {
            n++
        }
    }
    return n
}
```

An interface method cannot have type parameters. A generic method cannot implement an interface method.

## Exercises

1. Define a `Speaker` interface with `Speak() string` and make 3 types satisfy it
2. Write a function that accepts `io.Writer` and writes data to it
3. Compose two interfaces into one
4. Use type assertion to extract a concrete type from `any`
5. Add a compile-time check for your shapes
6. Complete the shape calculator in `project/shapes.go`
7. Implement a custom `io.Writer` that counts bytes written

## Sources

- https://go.dev/doc/go1.27 - generic methods and the rule for interfaces (checked 2026-12-16)
- https://go.dev/doc/go1.23 - range over function, the `iter` package, and iterator functions in `slices` and `maps` (checked 2026-12-16)
