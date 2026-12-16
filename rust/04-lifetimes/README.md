# Module 1.04: Lifetimes

## C# Bridge

C# has no syntax for lifetimes because it doesn't need any: the GC keeps every object alive as long as *any* reference exists. You can return a reference to a field, store it anywhere, and never think about whether the referent still lives — the GC handles it.

Rust has no GC, so when you return a reference (`&str`) or store one in a struct, the compiler must prove the referent outlives the reference. **Lifetimes are the syntax for that proof.** They are purely compile-time annotations — at runtime a reference is just a pointer; lifetimes cost nothing.

| C# | Rust |
|----|------|
| GC tracks reachability | Borrow checker tracks lifetimes |
| Return a field ref — always safe | Return a ref — must prove it outlives the caller's use |
| Store a ref in a class — fine | Store a ref in a struct — needs a lifetime parameter |
| `"literal"` is a `string` | `"literal"` is `&'static str` (lives for the whole program) |

## Theory

### The Problem Lifetimes Solve

```rust
fn dangling() -> &str {            // ERROR: missing lifetime
    let s = String::from("temp");
    &s                              // s dropped here; reference would dangle
}
```

Without lifetimes, the compiler can't tell whether a returned reference is safe. Lifetimes name the relationship: "this return lives at most as long as *this* input."

### Lifetime Annotations

```rust
fn longest<'a>(a: &'a str, b: &'a str) -> &'a str {
    if a.len() >= b.len() { a } else { b }
}
```

`'a` is a generic lifetime parameter. The signature says: "the returned `&str` lives at most as long as the *shorter* of `a` and `b`." The body just returns `a` or `b`, both of type `&'a str`, so it checks out.

Callers get the guarantee for free:
```rust
let r;
{
    let s = String::from("short lived");
    r = longest(s.as_str(), "longer literal");   // ERROR: s doesn't live long enough
}
println!("{r}");
```
`"longer literal"` is `&'static str`, but `s` is short-lived; the result's lifetime is bounded by the shorter input → compile error. No dangling reference ever.

### Lifetime Elision

Most references don't need explicit annotations. The compiler applies **elision rules**:

1. Each input `&` gets its own lifetime.
2. If exactly one input lifetime, it's assigned to all outputs.
3. If `&self`/`&mut self`, that lifetime is assigned to outputs.

So this needs no annotations:
```rust
fn parse_kv(line: &str) -> Option<(&str, &str)> {   // elided: out lives as long as line
    let eq = line.find('=')?;
    Some((&line[..eq], &line[eq + 1..]))
}
```

You write explicit lifetimes only when there are **multiple input references** and the output's relationship to them is ambiguous (like `longest`).

### `impl Trait` in the Return Position (Edition 2024)

In edition 2024, a return type of the form `impl Trait` captures all the lifetimes that are in scope. In edition 2021 it captured a lifetime only when the bounds named it. To capture only some parameters, write a `use<..>` bound. This syntax works in all editions.

```rust
fn words<'a>(text: &'a str) -> impl Iterator<Item = &'a str> + use<'a> {
    text.split_whitespace()
}
fn constant<'a>(x: &'a i32) -> impl Sized + use<> { *x }   // captures nothing
```

The second function returns a value that does not borrow from `x`. The caller can then drop `x` while it keeps the result.

### Structs Holding References

A struct that stores a reference needs a lifetime parameter — the struct can't outlive the data it borrows:

```rust
struct Config<'a> {
    name: &'a str,
    value: &'a str,
}
```

Now `Config<'a>` is only valid while the borrowed strings live. The compiler enforces it everywhere the struct is used.

### `'static` — The Program-Long Lifetime

```rust
let s: &'static str = "I live forever";
```

String literals are baked into the binary (`.rodata`) and live for the entire program → `&'static str`. `'static` is also the default bound for `T` in `static`/`const` items and for some trait bounds. It means "lives for the whole program," not "has a GC."

## Exercises

### Exercise 1: Longest

Implement `longest<'a>(a: &'a str, b: &'a str) -> &'a str` returning the longer slice. Then call it with two string literals and with a `String` + literal.

### Exercise 2: Parse Without Allocating

Implement `parse_kv(line: &str) -> Option<(&str, &str)>` that splits `"key=value"` into two borrowed slices pointing *into* `line` (no `String` allocation). Rely on lifetime elision.

### Exercise 3: A Borrowing Struct

Define `Config<'a>` holding `name: &'a str` and `value: &'a str`. Build one from `parse_kv`'s output and print it. Try moving the `String` it borrows from before the `Config` is dropped — observe the compile error.

### Exercise 4: `'static`

Print a `&'static str` literal and annotate its type explicitly to see that string literals outlive everything.

## Sources

- https://doc.rust-lang.org/edition-guide/rust-2024/rpit-lifetime-capture.html — capture rules for `impl Trait` in edition 2024 and `use<..>` (checked 2026-12-16).
