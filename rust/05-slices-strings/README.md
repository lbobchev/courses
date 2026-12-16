# Module 1.05: Slices & Strings

## C# Bridge

C# added `Span<T>` / `ReadOnlySpan<T>` to give you a safe, non-allocating view over an array, string, or native memory. Rust was built around this idea from day one — **slices** (`&[T]`, `&str`) are the most common way to pass "some contiguous data you can read but don't own."

| C# | Rust |
|----|------|
| `ReadOnlySpan<T>` | `&[T]` (shared slice) |
| `Span<T>` | `&mut [T]` (mutable slice, see module 3) |
| `string` (immutable, interned, on heap) | `String` (owned, growable) / `&str` (borrowed view) |
| `ReadOnlySpan<char>` | `&str` |
| `s.AsSpan(1..3)` | `&s[1..3]` |

The big mental shift: in C# `string` is one type. In Rust, **`String` is owned heap storage; `&str` is a borrowed view** (a fat pointer = pointer + length). String literals are `&str`. Functions that just *read* text take `&str` so they work with both `String` and literals.

## Theory

### Slices `&[T]`

A slice is a borrowed view into a contiguous run of `T`. It's a fat pointer (address + length); it borrows, it doesn't own:

```rust
let v = vec![10, 20, 30, 40];
let whole: &[i32] = &v;          // view of the entire Vec
let part:  &[i32] = &v[1..3];    // view of [20, 30]
println!("{:?}", part);          // [20, 30]
```

`&v[1..3]` is a half-open range: indices 1 and 2 (excludes 3). Bounds are checked — out-of-range panics (like C# `IndexOutOfRangeException`, but at runtime).

### String Slices `&str`

`&str` is just `&[u8]` guaranteed to be valid UTF-8. It's a borrowed view into a `String` or a string literal:

```rust
let s = String::from("hello");   // String: owned, on the heap
let view: &str = &s;             // &str: borrows from s
let lit: &str = "hi";            // &str: borrows from the binary (.rodata), 'static

fn first_word(s: &str) -> &str { // works with String OR literals
    match s.find(char::is_whitespace) {
        Some(i) => &s[..i],
        None => s,
    }
}
```

### `String` vs `&str`

| `String` | `&str` |
|----------|--------|
| Owned, growable, heap | Borrowed, fixed-length view |
| Like `StringBuilder` | Like `ReadOnlySpan<char>` |
| Can be mutated (`push_str`) | Read-only |
| Created by `String::from`, `.to_string()`, `.to_owned()` | Created by `&s`, `&s[a..b]`, literals |

Conversions:
```rust
let owned: String = "hi".to_string();   // &str -> String (allocates)
let borrowed: &str = &owned;            // String -> &str (free, just a view)
let back: String = borrowed.to_string(); // &str -> String (allocates)
```

Rule of thumb: **take `&str` in function parameters, return `String` only when you must allocate.** This is the Rust equivalent of "accept the most general type."

Since Rust 1.100, `str::trim_prefix` and `str::trim_suffix` remove one prefix or suffix. If the text does not match, they return the original slice. Slices (`[T]`) have the same two methods.

```rust
assert_eq!("v1.2".trim_prefix("v"), "1.2");
assert_eq!("main.rs".trim_suffix(".rs"), "main");
```

### Iteration

```rust
for word in text.split_whitespace() {   // yields &str borrowing from text
    println!("{word}");
}

for b in bytes.iter() { ... }           // yields &i32 from &[i32]
```

## Exercises

### Exercise 1: First Word

Implement `first_word(s: &str) -> &str` returning the slice up to the first whitespace (or the whole string if none). Note it returns a **borrowed** slice — lifetime elision ties it to the input.

### Exercise 2: Word Frequency

Implement `word_count(text: &str) -> HashMap<&str, usize>` using `split_whitespace()` and `counts.entry(word).or_insert(0)`. The returned map's keys borrow from the input (no allocation per word).

### Exercise 3: Sort and Print

In `main`, count a sample sentence, collect the `HashMap` into a `Vec`, sort by frequency descending, and print. Also demonstrate one `String` → `&str` and one `&str` → `String` conversion.

## Sources

- https://blog.rust-lang.org/2026/11/12/Rust-1.100.0/ — `str::trim_prefix`, `str::trim_suffix`, `[T]::trim_prefix`, `[T]::trim_suffix` are stable in 1.100.0 (checked 2026-12-16).
