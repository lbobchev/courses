# Rust for C# Engineers — Learn-by-Doing

A progressive, project-based Rust curriculum for experienced C# developers. Each module builds on the previous, moving from toolchain basics through ownership, borrowing, lifetimes, traits, and a final mini-grep capstone. Every lesson ships theory with C# comparisons, starter code with `// TODO:` stubs, and a complete reference solution.

## Prerequisites

Tested with: Rust 1.100.1 (Docker image `rust:1.100`), edition 2024, Cargo resolver 3, on 2026-12-16. See `UPDATES.md`.

- 7+ years of C# (you know programming — we skip the basics)
- Unix/Linux environment
- Rust toolchain 1.100 or newer: `rustup`, `cargo`, `rustc` (install via https://rustup.rs). Add the tools for the lint and format steps with `rustup component add clippy rustfmt`.
- `rust-analyzer` + `codelldb` for in-editor debugging (already configured in nvim)

## Course Structure

| # | Module | Project | Key C# Contrast |
|---|--------|---------|-----------------|
| 1 | **Toolchain & Hello Rust** | CLI greeter | `cargo run` vs `dotnet run`, `println!` macro, `fn main()` vs `Main()` class |
| 2 | **Ownership & Move** | Pixel buffer transformer | GC vs ownership, move vs reference-copy, `Copy` vs `Clone` |
| 3 | **Borrowing & References** | In-place text formatter | `&`/`&mut` vs `ref`/`out`/`in`, aliasing rules |
| 4 | **Lifetimes** | Cached `&str` token parser | `'a` annotations, `'static` — no C# analogue (GC hides it) |
| 5 | **Slices & Strings** | Word frequency counter | `&[T]`/`&str` vs `Span<T>`, `String` vs `string` |
| 6 | **Structs, Enums & Matching** | JSON-ish token parser | ADT enums, `Option`/`Result` vs null/exceptions, `match` vs `switch` |
| 7 | **Traits & Generics** | Pluggable shape renderer | traits vs interfaces, trait bounds vs `where`, `dyn` vs `object` |
| 8 | **Final: Mini-grep** | Capstone CLI | iterator chains, `?` propagation, traits, ownership in practice |

## How to Use Each Module

Every module follows the same structure:

```
module-name/
├── README.md      # Theory + C# analogies + exercises
├── project/       # Starter code (fill in // TODO: sections)
│   ├── Cargo.toml
│   └── src/main.rs
└── solution/      # Complete reference implementation
    ├── Cargo.toml
    └── src/main.rs
```

**Workflow:**
1. Read the README for theory and C# comparisons
2. Open the `project/` folder and edit `src/main.rs`
3. Run with `cargo run` (from the `project/` directory)
4. Verify output; run `cargo clippy` for lint-style feedback
5. Compare with `solution/` when stuck or to check your work

## Quick Start

```bash
cd 01-toolchain/project
cargo run                  # builds and runs the project
cargo run -- Alice        # passes arguments to the program
cargo clippy              # lints (treat warnings seriously in Rust)
cargo fmt --check         # checks the code format
```

Debugging in nvim: set a breakpoint with `<leader>bp`, start with `<leader>db`, pick **"Launch file (codelldb)"**, and point it at the `target/debug/<binary>` that `cargo build` produces.

## Key Differences from C# at a Glance

| C# | Rust |
|----|------|
| GC manages memory | Ownership + borrow checker (no GC) |
| `null` / nullable refs | `Option<T>` (no null) |
| Exceptions (`throw`/`try`/`catch`) | `Result<T, E>` + `?` operator |
| Classes, inheritance | Structs + enums, no inheritance (composition + traits) |
| `interface` (nominal) | `trait` (nominal, impl blocks) |
| `where T : IComparable` | `where T: Ord` (trait bounds) |
| `object` / boxing | `dyn Trait` (trait objects) |
| `ref` / `out` / `in` | `&` / `&mut` (borrowing) |
| `Span<T>` / `ReadOnlySpan<T>` | `&[T]` / `&str` (slices) |
| `string` (immutable, interned) | `String` (owned) / `&str` (borrowed) |
| `IEnumerable<T>` + LINQ | `Iterator` trait + adapter methods |
| `using` / `IDisposable` | `Drop` trait (RAII) |
| `Task` / `async`/`await` | `std::thread` / `async`/`await` (different runtime model) |
| `Console.WriteLine($"...")` | `println!("...")` macro |
| `using System;` (namespace) | `use std::...;` (crate items) |

## A Note on the Learning Curve

Rust's borrow checker is the feature most unlike C#. Expect to "fight the compiler" early — this is normal and intentional. The compiler is enforcing invariants that C# checks at runtime (null, aliasing, data races) at compile time instead. Once internalized, the borrow checker becomes a design tool, not an obstacle. Modules 2–4 are where this shift happens.
