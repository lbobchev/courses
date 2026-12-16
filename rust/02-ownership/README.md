# Module 1.02: Ownership & Move Semantics

## C# Bridge

In C#, assigning a reference variable (`var b = a;` where `a` is a class instance) makes `b` point to the same object. Both references stay valid; the GC keeps the object alive while any reference exists. Copying happens implicitly and freely.

Rust has no GC. Instead, every value has exactly **one owner**. Assigning a non-`Copy` value (`let b = a;` where `a` is a `String`) **moves** the value: `b` now owns it, and `a` is no longer usable. There is no sharing, no refcount, no GC — the compiler tracks ownership statically and inserts the deallocation (`drop`) when the owner goes out of scope.

| C# | Rust |
|----|------|
| GC traces references | Single owner, dropped at scope end |
| `var b = a;` shares the object | `let b = a;` moves the value (`a` dead) |
| `a.Clone()` when you want a copy | `a.clone()` when you want a copy |
| `struct` (value type) copies on assign | `#[derive(Copy, Clone)]` types copy on assign |
| `using` / `IDisposable` | `Drop` trait (called automatically) |

## Theory

### The Three Ownership Rules

1. Each value has a **single owner** at compile time.
2. When the owner goes out of scope, the value is **dropped** (memory freed).
3. Assigning or passing a value **moves** it (for non-`Copy` types) — the old owner is invalidated.

### Move Semantics

```rust
let a = String::from("hi");   // a owns the String (heap data + ptr/len/cap on stack)
let b = a;                    // MOVE: b now owns it; a is dead
println!("{a}");              // COMPILE ERROR: borrow of moved value `a`
```

Why move? `String` owns heap-allocated bytes. If `a` and `b` both pointed at the same heap buffer and both tried to free it on drop, that's a double-free. C# avoids this with GC; Rust avoids it by making sharing impossible at compile time — only one owner.

To keep both, explicitly clone:
```rust
let a = String::from("hi");
let b = a.clone();            // deep copy of the heap data
println!("{a} {b}");          // both valid
```

### `Copy` vs `Clone`

Types whose values are entirely self-contained on the stack (no heap, no shared resources) can implement `Copy`. Copying them is just bitwise — no double-free risk. Assigning a `Copy` value copies instead of moves:

```rust
let x: i32 = 5;
let y = x;                    // COPY (i32: Copy) — x still usable
println!("{x} {y}");
```

`Copy` is a marker: you derive it on small value types:
```rust
#[derive(Copy, Clone, Debug)]
struct Point { x: i32, y: i32 }

let p = Point { x: 1, y: 2 };
let q = p;                    // copied, p still usable
```

`Clone` is the general trait (explicit `.clone()`). `Copy` requires `Clone` but makes the copy implicit. `String`, `Vec`, `HashMap` are `Clone` but **not** `Copy` (they own heap).

### Functions Take Ownership

Passing a value to a function by value is a move (for non-`Copy` types):
```rust
fn takes_it(s: String) { /* s dropped here at scope end */ }

let s = String::from("hi");
takes_it(s);
// println!("{s}");  // ERROR: s was moved into the function
```

Returning a value moves ownership back out:
```rust
fn make_it() -> String { String::from("hi") }   // ownership moves to caller
```

### `Drop` — RAII instead of `IDisposable`

When an owner's scope ends, Rust calls `Drop::drop` automatically. No `using`, no `Dispose()`, no forgotten cleanup:

```rust
{
    let s = String::from("hi");
}   // <- s dropped here, heap freed
```

You can implement `Drop` for your own types (covered later); for now, deriving nothing and relying on the default `Drop` is enough.

Since Rust 1.100 the standard library has `core::mem::DropGuard`. It runs a closure when it is dropped, and `dismiss` cancels the closure. Use it when a cleanup action must run on every exit path of a function.

## Exercises

### Exercise 1: Fix the Move

The starter code has a move error. Make it compile by either cloning the value or reordering the use so it happens before the move.

### Exercise 2: Pixel Buffer

Implement `Pixel` and `invert_image(image: Vec<Pixel>) -> Vec<Pixel>`. The function **takes ownership** of the buffer (a move) and returns a new owned buffer. Observe that the caller's original is unusable afterwards. Then call it a second time with `.clone()` to keep the original.

### Exercise 3: Copy vs Move

Add a `Point { x: i32, y: i32 }` that derives `Copy, Clone`. Write a function that takes a `Point` by value. Show that the caller's `Point` is still usable afterwards — because `Copy` types are copied, not moved.

## Sources

- https://blog.rust-lang.org/2026/11/12/Rust-1.100.0/ — `core::mem::DropGuard` is stable in 1.100.0 (checked 2026-12-16).
