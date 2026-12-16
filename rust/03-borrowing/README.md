# Module 1.03: Borrowing & References

## C# Bridge

In C#, `ref`/`out`/`in` let a method read or write through a caller's variable. The compiler checks `ref` vs `out` but does **not** prevent aliasing — two references to the same object can coexist freely, and a `ref` parameter can race with another reference. Safety is a runtime (or developer) concern.

Rust borrowing is C#'s `ref`/`out`/`in` **with the safety turned on at compile time**:

| C# | Rust | Meaning |
|----|------|---------|
| `in T` / `ref readonly` | `&T` | shared, read-only |
| `ref` / `out` | `&mut T` | exclusive, read-write |
| `ref readonly` + `ref` together? allowed | `&` + `&mut` together | **forbidden** |

The core rule that has no C# equivalent: **you may have many shared references (`&`), OR exactly one mutable reference (`&mut`), but never both at the same time.** This single rule eliminates data races at compile time.

## Theory

### The Borrowing Rules

1. At any point, a value has **either** many `&T` borrows **or** one `&mut T` borrow — never a mix.
2. References must never outlive the data they point to (no dangling references — see module 4).

### `&T` — Shared Reference

```rust
fn len(s: &String) -> usize { s.len() }   // borrows immutably, read-only

let s = String::from("hi");
let n = len(&s);     // &s creates a shared borrow
println!("{s}");     // s still usable — a shared borrow doesn't move
```

Multiple shared borrows are fine:
```rust
let a = &s;
let b = &s;          // two shared borrows, both valid
```

### `&mut T` — Exclusive Reference

```rust
fn push(s: &mut String) { s.push('!'); }

let mut s = String::from("hi");
push(&mut s);        // exclusive borrow
```

Only one `&mut` at a time:
```rust
let a = &mut s;
let b = &mut s;      // ERROR: cannot borrow `s` as mutable more than once
```

And you cannot mix:
```rust
let a = &s;          // shared
let b = &mut s;      // ERROR: cannot borrow `s` as mutable because it is also borrowed as immutable
println!("{a}");
```

### Non-Lexical Lifetimes (NLL)

A borrow ends at its **last use**, not at the lexical end of scope. This makes common patterns compile:
```rust
let mut s = String::from("hi");
let r = &s;            // shared borrow
println!("{r}");       // last use of r -> borrow ends here
let r2 = &mut s;       // OK: r's borrow already ended
r2.push('!');
```

### Why? No Data Races

The rule guarantees that if someone is mutating, nobody else is reading. With threads (module 8 of the C course, and Rust's `Send`/`Sync` later), this is what makes safe concurrency tractable. In C#, you reach for `lock`; in Rust, the borrow checker often proves you don't need one.

### Borrowing Slices

`&mut [T]` borrows a slice of a `Vec` mutably; `&[T]` borrows it read-only. These are the workhorses of in-place transformation (see exercises).

## Exercises

### Exercise 1: In-Place Shout

Implement `shout(chars: &mut [char])` that uppercases every ASCII character in place. Use `iter_mut()` and `make_ascii_uppercase()`.

### Exercise 2: Reverse with Two Pointers

Implement `reverse(chars: &mut [char])` that reverses the slice in place using two indices (`start`/`end`) and `chars.swap(start, end)` — the same two-pointer pattern as the C `str_reverse` exercise, but now memory-safe.

### Exercise 3: Read-Only Count

Implement `count_alpha(chars: &[char]) -> usize` using a **shared** reference. Use `chars.iter().filter(...).count()`. Notice that the caller still has full access to the data afterwards.

### Exercise 4: Provoke the Borrow Checker

In `main`, create a shared borrow of the `Vec`, then try to call `shout(&mut ...)` before the shared borrow's last use. Uncomment it and read the compiler error — this is the aliasing rule in action.

## Sources

- https://doc.rust-lang.org/edition-guide/rust-2024/index.html — the edition 2024 changes do not change the borrowing rules of this module (checked 2026-12-16).
