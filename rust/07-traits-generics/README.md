# Module 1.07: Traits & Generics

## C# Bridge

C# generics are runtime-erased (one `List<int>` and `List<string>` share `List<>` at IL level) with `where` constraints on interfaces. Traits are Rust's answer to interfaces, but generics are **monomorphized** — the compiler generates a fresh copy of `fn render<T: Shape>` for each concrete `T` used, so calls are direct (no vtable). For when you do want runtime polymorphism, Rust has trait objects (`dyn Trait`).

| C# | Rust |
|----|------|
| `interface IShape { ... }` | `trait Shape { ... }` |
| `class C : IShape { ... }` | `impl Shape for C { ... }` |
| default interface methods | default trait methods |
| `where T : IShape` | `where T: Shape` (trait bound) |
| `IEnumerable<T>` + LINQ | `Iterator` trait + adapters |
| `object` / interface variable | `dyn Trait` (trait object, vtable) |
| `List<IShape>` (refs share) | `Vec<Box<dyn Shape>>` (boxed trait objects) |
| `Convert.From` / `implicit operator` | `From`/`Into` traits |

## Theory

### Defining and Implementing a Trait

```rust
trait Shape {
    fn area(&self) -> f64;
    fn name(&self) -> &'static str { "shape" }   // default method
}

struct Circle { radius: f64 }

impl Shape for Circle {
    fn area(&self) -> f64 { std::f64::consts::PI * self.radius * self.radius }
    fn name(&self) -> &'static str { "circle" }  // override the default
}
```

A trait is a contract; `impl Trait for Type` fulfills it. Unlike C#, the `impl` is separate from the type definition — you can implement a trait for a type from another crate (with some rules). Default methods mirror C# default interface methods.

### Trait Bounds (Generics)

```rust
fn render_generic<T: Shape>(s: &T) {
    println!("{}: area {:.2}", s.name(), s.area());
}
```

`<T: Shape>` is the `where T : IShape` equivalent. The compiler generates a specialized copy per `T` used — **monomorphization**. Calls are static, no vtable, often inlined. This is why Rust generics have zero runtime overhead.

The `where` clause form is clearer for complex bounds:
```rust
fn render<T>(s: &T) where T: Shape { ... }
```

### `impl Trait` — Shorthand

```rust
fn make_shape() -> impl Shape { Circle { radius: 1.0 } }
```

`impl Trait` in return position means "some type implementing `Shape`, chosen by the function." It's still static dispatch — the caller gets a concrete (if hidden) type. In edition 2024 this type captures all lifetimes in scope (see the `use<..>` bound in the module on lifetimes).

### Trait Objects (`dyn Trait`) — Runtime Dispatch

```rust
fn render_dyn(s: &dyn Shape) {
    println!("{}: area {:.2}", s.name(), s.area());
}
```

`&dyn Shape` is a fat pointer (data pointer + vtable pointer) — exactly like a C# interface reference. Dispatch is virtual. Use this when you need a collection of *different* types sharing a trait:

```rust
let shapes: Vec<Box<dyn Shape>> = vec![
    Box::new(Circle { radius: 1.0 }),
    Box::new(Rectangle { width: 2.0, height: 3.0 }),
];
for s in &shapes { render_dyn(s); }
```

`Box<dyn Shape>` puts the value on the heap with a vtable (like boxing to an interface in C#). Tradeoff: dynamic dispatch + a heap allocation, but heterogeneous collections.

Since Rust 1.86 a trait object converts to the trait object of its supertrait (trait upcasting):

```rust
trait Supertrait {}
trait Shape: Supertrait {}
fn upcast(s: &dyn Shape) -> &dyn Supertrait { s }
```

### Generic vs `dyn` — When?

- **Generic** (`<T: Shape>`): fastest, zero overhead, but one concrete type per call site.
- **`dyn`**: flexible at runtime (mixed types in one collection), small vtable cost.

Prefer generic unless you need runtime polymorphism.

### Standard Traits

Rust's power comes from ubiquitous standard traits:

| Trait | C# analogue | Purpose |
|-------|-------------|---------|
| `Display` | `ToString()` | user-facing formatting (`{}`) |
| `Debug` | `DebuggerDisplay` | developer formatting (`{:?}`) |
| `Clone` | `ICloneable` | explicit copy |
| `Copy` | (value types) | implicit bitwise copy |
| `From`/`Into` | `implicit operator`/`Convert` | type conversion |
| `Iterator` | `IEnumerable<T>` + LINQ | lazy chains |

Most are derivable: `#[derive(Debug, Clone, Copy)]`.

## Exercises

### Exercise 1: Shape Trait

Define `trait Shape` with `fn area(&self) -> f64` and a default `fn name(&self) -> &'static str { "shape" }`. Implement it for `Circle { radius }`, `Rectangle { width, height }`, and `Square { side }`. Override `name` in each.

### Exercise 2: Generic Render

Implement `render_generic<T: Shape>(s: &T)` that prints the name and area. Call it for each shape — these are compile-time specialized.

### Exercise 3: Dynamic Render

Implement `render_dyn(s: &dyn Shape)`. Build a `Vec<Box<dyn Shape>>` of mixed shapes and render each — runtime polymorphism via a vtable.

### Exercise 4: `From` Trait

Implement `impl From<f64> for Circle` so `Circle::from(9.0)` constructs a circle. Add the resulting circle to your `Vec<Box<dyn Shape>>`.

## Sources

- https://blog.rust-lang.org/2025/04/03/Rust-1.86.0/ — trait upcasting (checked 2026-12-16).
- https://doc.rust-lang.org/edition-guide/rust-2024/rpit-lifetime-capture.html — lifetime capture of `impl Trait` in edition 2024 (checked 2026-12-16).
