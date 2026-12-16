# Updates to the Rust course

This update moves the course to Rust 1.100.0 (released 2026-11-12) and edition 2024. The work date is 2026-12-16. The tests ran in the Docker image `rust:1.100`, which holds the toolchain 1.100.1.

| Module | Change | Why | Source (URL) |
|--------|--------|-----|--------------|
| All 16 `Cargo.toml` files | `edition = "2024"` and `rust-version = "1.100"` | Target edition and minimum compiler. Edition 2024 implies resolver 3. | https://doc.rust-lang.org/edition-guide/rust-2024/cargo-resolver.html |
| All `Cargo.lock` files | Regenerated with 1.100. The files did not change (no dependencies). | Make sure the lock files match the toolchain. | https://blog.rust-lang.org/2026/11/12/Rust-1.100.0/ |
| 01-toolchain | Manifest example uses edition 2024. New text on `edition`, `rust-version`, resolver 3, and `cargo fix --edition`. | The old text showed edition 2021. | https://doc.rust-lang.org/edition-guide/rust-2024/cargo-resolver.html |
| 01-toolchain | New rows `cargo add` and `cargo info` in the command table. | Common Cargo commands that the table did not list. | https://doc.rust-lang.org/cargo/commands/cargo-add.html , https://doc.rust-lang.org/cargo/commands/cargo-info.html |
| 01-toolchain | Note that `std::env::set_var` and `remove_var` are `unsafe` in edition 2024. | Edition 2024 rule, next to the `use std::env` text. | https://doc.rust-lang.org/edition-guide/rust-2024/index.html |
| 01-toolchain | New subsection "What Is New in Rust 1.100": dependency cooldown, `cargo::unused_dependencies`, stable `!`. | New in 1.100.0. | https://blog.rust-lang.org/2026/11/12/Rust-1.100.0/ |
| 02-ownership | One paragraph on `core::mem::DropGuard`. | Stable in 1.100.0, and the module teaches `Drop`. | https://blog.rust-lang.org/2026/11/12/Rust-1.100.0/ |
| 04-lifetimes | New subsection on lifetime capture of `impl Trait` in return position and `use<..>`. | Edition 2024 captures all lifetimes in scope. | https://doc.rust-lang.org/edition-guide/rust-2024/rpit-lifetime-capture.html |
| 05-slices-strings | Paragraph and example for `str::trim_prefix` and `str::trim_suffix`. | Stable in 1.100.0. | https://blog.rust-lang.org/2026/11/12/Rust-1.100.0/ |
| 05-slices-strings/solution | `sort_by(\|a, b\| b.1.cmp(&a.1))` became `sort_by_key(\|entry\| std::cmp::Reverse(entry.1))`. | Clippy 0.1.100 rejects the old form with `-D warnings`. The output is the same. | https://blog.rust-lang.org/2026/11/12/Rust-1.100.0/ |
| 06-structs-enums | New text on `let ... else`, let chains (edition 2024), `Option::is_none_or`, and the never type `!`. | Let chains stable in 1.88 for edition 2024. `!` stable in 1.100. | https://blog.rust-lang.org/2025/06/26/Rust-1.88.0/ , https://doc.rust-lang.org/std/option/enum.Option.html#method.is_none_or |
| 07-traits-generics | Note on edition 2024 capture rules in the `impl Trait` section. New example of trait upcasting. | Upcasting is stable since 1.86. | https://blog.rust-lang.org/2025/04/03/Rust-1.86.0/ |
| 02, 04, 07, 08 solutions | `cargo fmt` applied (rustfmt style edition 2024). | `cargo fmt --check` must pass. | https://doc.rust-lang.org/edition-guide/rust-2024/index.html |
| 02-ownership/project | The body of `main` is now a list of `TODO` steps. It does not call `invert_image` before the learner writes it. | The starter did not build (error E0425). A starter must build. | https://doc.rust-lang.org/error_codes/E0425.html |
| README.md | "Tested with" line, toolchain version, `rustup component add clippy rustfmt`, `cargo fmt --check` in the Quick Start. | Versions and setup steps. | https://blog.rust-lang.org/2026/11/12/Rust-1.100.0/ |

Modules 03-borrowing and 08-final needed no lesson change. Their `## Sources` sections say so.

The audit list also named these topics. The course does not teach them, so no text was added: `unsafe extern`, `&raw`, async closures, `async fn` in traits, `LazyLock`, `#[expect]`, the `gen` keyword.

## Verification

Run on a copy of the course in Docker (`rust:1.100`, toolchain 1.100.1). The step that installs `clippy` and `rustfmt` used the host CA bundle because of TLS interception.

1. `cargo fix --edition --allow-no-vcs` on the edition 2021 copy of each of the 16 crates: it changed no source file.
2. `cargo build` in each `solution/`: 0 warnings (8 of 8).
3. `cargo clippy --all-targets -- -D warnings` in each `solution/`: passes (8 of 8).
4. `cargo fmt --check` in each `solution/` and each `project/`: passes (16 of 16).
5. `cargo test` in each `solution/`: `test result: ok. 0 passed; 0 failed` (the course has no unit tests).
6. `cargo run` of `01-toolchain/solution -- Alice` printed `Hello, Alice!`. `08-final/solution` printed the matching lines for a sample file, with and without `IGNORE_CASE=1`.
7. `cargo build` in each `project/`: 8 of 8 build. `02-ownership/project` did not build before the update, because the starter called `invert_image` before the learner wrote it. The starter `main` is now a list of `TODO` steps.
8. The new code snippets (let chain, `let ... else`, `use<..>`, `LazyLock`, upcasting, `Result<u8, !>`, `trim_prefix`, `trim_suffix`, `is_none_or`, `unsafe` `set_var`) compiled and ran on 1.100.1 in edition 2024. A `set_var` call without `unsafe` fails with error E0133.
