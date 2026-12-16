# Module 1.08: Final — Mini-grep (Capstone)

## C# Bridge

This capstone ties together everything from modules 1–7. The C# equivalent would be a ~30-line program: `File.ReadAllLines` returns a `string[]`, a `Where(line => line.Contains(query))` filters, and a `foreach` prints — all under the GC, with `try`/`catch` for IO errors and no thought for ownership.

In Rust you'll write the same shape of program, but every concept shows up explicitly: `Config` owns its `String`s, `search` returns `Vec<&'a str>` borrowing from the file contents, errors propagate with `?` through `Result`, the iterator chain (`lines().filter().collect()`) replaces LINQ, and `Box<dyn Error>` collects any error type.

| C# | Rust (this module) |
|----|------|
| `File.ReadAllLines` | `fs::read_to_string` |
| `args` via `Main(string[] args)` | `env::args().collect()` |
| `Where(...)` LINQ | `.lines().filter(...).collect()` |
| `try`/`catch` | `Result` + `?` |
| `catch (Exception e)` | `Box<dyn Error>` |
| `Environment.GetEnvironmentVariable` | `env::var` |

## Theory

### Program Design

```
env::args() ──▶ parse_config ──▶ Config (owns Strings)
                                        │
                                        ▼
                              run(config) ──▶ fs::read_to_string ──▶ contents (owned String)
                                        │                                    │
                                        ▼                                    ▼
                            search(query, &contents) ◀─── borrows ────────┘
                                        │
                                        ▼
                              Vec<&str> (borrows from contents)
                                        │
                                        ▼
                                  print each line
```

Notice the ownership flow: `run` owns the file `contents`; `search` borrows it and returns borrowed lines; the borrows are valid only while `contents` lives. The lifetime `'a` on `search` encodes exactly that.

### Iterator Chains (Rust's LINQ)

```rust
contents
    .lines()                                    // Iterator<Item = &str>
    .filter(|line| line.contains(query))        // lazy, like Where()
    .collect()                                  // Vec<&str>
```

Rust iterators are **lazy** (like LINQ's deferred execution) and **zero-cost** (compiled to tight loops). `.map()`, `.filter()`, `.enumerate()`, `.zip()` compose just like LINQ.

### Error Propagation with `?`

```rust
fn run(config: &Config) -> Result<(), Box<dyn Error>> {
    let contents = fs::read_to_string(&config.file_path)?;   // ? on IO error
    ...
    Ok(())
}
```

`?` returns early on `Err`. `Box<dyn Error>` is the "any error" type (like C# `Exception`) — it boxes the concrete error behind the `Error` trait so one return type covers `io::Error`, `ParseIntError`, etc.

### Lifetimes in `search`

```rust
fn search<'a>(query: &str, contents: &'a str) -> Vec<&'a str> {
    contents.lines().filter(|line| line.contains(query)).collect()
}
```

The returned lines borrow from `contents` (`'a`). `query` needs no lifetime in the return (it's only read, not returned), so elision / a separate implicit lifetime handles it.

## Exercises

### Exercise 1: Config

Implement `Config { query: String, file_path: String, ignore_case: bool }` and `parse_config(args: &[String]) -> Result<Config, &'static str>`. Require at least 3 args (`program query file`); read `IGNORE_CASE=1` from the environment via `env::var`.

### Exercise 2: Search

Implement `search<'a>(query: &str, contents: &'a str) -> Vec<&'a str>` returning lines containing `query` (case-sensitive). Use `lines().filter(...).collect()`.

### Exercise 3: Case-Insensitive Variant

Implement `search_case_insensitive<'a>(...)` that lowercases both the query and each line before comparing.

### Exercise 4: Run with `?`

Implement `run(config: &Config) -> Result<(), Box<dyn Error>>` that reads the file (`fs::read_to_string`), dispatches to the right `search`, and prints results. In `main`, parse args, call `run`, and handle both error paths with `process::exit(1)` + `eprintln!`.

### Try It

```bash
cargo run -- the poem.txt       # prints lines containing "the"
IGNORE_CASE=1 cargo run -- THE poem.txt   # case-insensitive
```
(Create a `poem.txt` in the project dir to test, or point at any text file.)

## Sources

- https://doc.rust-lang.org/edition-guide/rust-2024/index.html — edition 2024 changes; the code in this module compiles on edition 2024 with no source change (checked 2026-12-16).
