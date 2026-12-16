# Spec: currency update of the existing language courses (December 2026)

Read `WAVE-2026-12.md` first. This spec is for `go`, `rust`, `python`, `react`, `angular`, and `clang`.

## Scope (same for all six courses)

The task is a CURRENCY update. It is not a rewrite.

Keep: the module list, the folder names, the teaching order, the "for C# engineers" framing of `go`, `rust`, `python`, `react`,
`angular` (owner decision of 2026-12-16: keep it), and every correct sentence.

Change:

1. Version pins and build files (`go.mod`, `Cargo.toml`, `package.json`, `tsconfig.json`, `angular.json`, and so on).
2. An API that the target version deprecated or removed.
3. An idiom that the target version replaced with a better one (in the lesson text, in `project/`, and in `solution/`).
4. A statement that is wrong for the target version.
5. A short new subsection (maximum 30 lines for each module) for an important new feature, only where the module already teaches
   that topic. Read the release notes before you write it.

Deliver for each course:

1. The updated files.
2. `<course>/UPDATES.md`: one table with the columns `Module | Change | Why | Source (URL)`. One row for each change. Add a first
   paragraph with the target versions and the date 2026-12-16.
3. A `## Sources` section at the end of each module `README.md` that you changed (the rules are in `WAVE-2026-12.md` section 3).
4. The course `README.md`: correct the versions and add a line "Tested with: ...". Keep the C# framing. Correct wrong Quick Start steps.

Verification for each module: build and run `project/` and `solution/` with the target toolchain in Docker, on a copy in your
scratchpad. The starter must build. The solution must build with no warnings and must run. Record the commands and the results in
your report and in `UPDATES.md` under a "Verification" heading. These courses have few tests; do not add a test framework.

Check each version below again on the official page before you use it. The values are from the registries on 2026-12-16.

## go — target Go 1.27 (released 2026-08-19), image `golang:1.27`

Sources: https://go.dev/doc/go1.27 and the release notes of 1.23 to 1.26 (https://go.dev/doc/go1.26 and so on).

1. Every `go.mod`: `go 1.27`.
2. Run `go vet ./...` and `go fix -diff ./...` (the modernizers from Go 1.26) in the container. Apply the suggestions that fit.
3. Audit list (apply where the code or the text uses the old form):
   - `interface{}` -> `any`.
   - Counting loops `for i := 0; i < n; i++` -> `for i := range n` where it is the idiom (Go 1.22). Keep a 3-clause loop where
     the lesson explains loops. Make the text about the loop variable correct: Go 1.22 makes one variable for each iteration.
   - `wg.Add(1)` + `go func() { defer wg.Done() ... }()` -> `wg.Go(func() { ... })` (Go 1.25). Explain the two forms one time.
   - `errors.As` : add `errors.AsType[T]` (Go 1.26) next to it.
   - `math/rand` -> `math/rand/v2`. No `rand.Seed`.
   - `min`, `max`, `clear` (Go 1.21); the `slices`, `maps`, `cmp` packages; `log/slog` where the code logs.
   - Iterators (range over function, Go 1.23) and generic methods (Go 1.27): a short subsection in the module that teaches
     interfaces or types.
   - `encoding/json/v2`: read the Go 1.27 release notes and state its exact status in `07-http`. Do not move the code to it unless
     it is stable in Go 1.27.
   - `07-http`: keep the `http.ServeMux` method patterns; add `http.CrossOriginProtection` (Go 1.25) if the release notes confirm it.
   - `05-goroutines` / `06-concurrency`: add `testing/synctest` (Go 1.25) and the goroutine leak profile (Go 1.27) as short notes
     if the release notes confirm them.
4. The Quick Start in `go/README.md` says `go mod init todo`, but the `go.mod` file exists. Correct it.
5. Verify: `go build ./...`, `go vet ./...`, and one `go run` of each solution with sample input.

## rust — target Rust 1.100.0 (released 2026-11-12), edition 2024, image `rust:1.100`

Sources: https://blog.rust-lang.org/releases/ , https://doc.rust-lang.org/edition-guide/rust-2024/ , https://releases.rs/ .

1. Every `Cargo.toml`: `edition = "2024"` and `rust-version = "1.100"`. Regenerate each `Cargo.lock` that exists. Do not add new ones.
2. In the container: `cargo fix --edition --allow-no-vcs` on the copy (to find edition changes), then `cargo build`,
   `cargo clippy --all-targets -- -D warnings`, `cargo fmt --check`, `cargo test`, and `cargo run` with sample input.
3. Audit list (add or correct only in the module that teaches the topic):
   - Edition 2024: capture rules for `impl Trait` in return position and `use<..>`, `if let` temporary scope, `unsafe extern`,
     `unsafe` for `std::env::set_var`, the `gen` keyword reservation.
   - `let` chains (1.88, edition 2024), `let ... else`, `LazyLock` / `LazyCell` (1.80), `#[expect]` (1.81), `&raw` (1.82),
     async closures (1.85), `async fn` and `impl Trait` in traits (1.75), trait upcasting (1.86), `Option::is_none_or`.
   - The never type `!` (read the 1.100.0 announcement and state exactly what became stable).
   - Cargo: the resolver default for edition 2024, `cargo add`, `cargo info`, and the 1.100 items (dependency cooldown, the warning
     for unused dependencies) only if the announcement confirms them.
4. Keep the "nvim" setup lines in `rust/README.md`.

## python — target Python 3.15 (3.15.0 released 2026-10-09), image `python:3.15-slim`

Sources: https://docs.python.org/3/whatsnew/3.15.html , 3.14, 3.13, 3.12 "What's New" pages, https://fastapi.tiangolo.com/release-notes/ ,
https://docs.pydantic.dev/latest/ , https://docs.astral.sh/uv/ .

1. Replace "Python 3.10+" and similar lines with Python 3.15. State the oldest version that each new syntax needs.
2. Modules with third-party packages (`02-types-testing`: pytest; `06-async-fastapi` and `08-final`: fastapi, pydantic, uvicorn,
   httpx): add one `pyproject.toml` in the module folder with `requires-python = ">=3.13"` and the dependencies with a lower bound
   from PyPI today (`python3 -m pip index versions <name>`). Show `uv sync` / `uv run` as the main commands and `python -m venv` +
   `pip install` as the second way. Read the uv documentation first.
3. Audit list:
   - Typing: built-in generics (`list[int]`), `X | None`, PEP 695 type parameters (`def f[T](x: T) -> T`, `type Alias = ...`),
     `typing.override`, `Self`, `TypeIs`, `ReadOnly`; deferred annotations (PEP 649/749, Python 3.14) - remove
     `from __future__ import annotations` only if the code still works. Replace `typing.Callable` with `collections.abc.Callable`.
   - 3.14: template strings (PEP 750), `except A, B:` without parentheses (PEP 758), the supported free-threaded build (PEP 779).
   - 3.15: explicit lazy imports (PEP 810), `frozendict`, the UTF-8 default (PEP 686). Read the page; state only what it says.
   - asyncio: `asyncio.run`, `asyncio.TaskGroup`, `asyncio.timeout`; no `get_event_loop()`.
   - FastAPI: `lifespan` (not `@app.on_event`), `Annotated[...]` dependencies, Pydantic v2 names (`model_dump`, `model_validate`,
     `field_validator`, `ConfigDict`), the `fastapi dev` command, `TestClient`.
   - Dataclasses: `slots=True`, `kw_only=True`. Pattern matching: keep; correct the version line.
   - Tools: uv, ruff, mypy or pyright. One short box in `01-migration` and `02-types-testing`.
4. Verify in the container: `python -m compileall`, run each solution with its sample data, run `pytest` in `02-types-testing`,
   import the FastAPI apps and call them through `TestClient` in a scratch script (not committed).

## react — targets: React 19.3, Next.js 16.5, Vite 8, image `node:24-slim`

Registry values on 2026-12-16: react 19.3.1, next 16.5.2, vite 8.4.4, typescript 7.0.2, @vitejs/plugin-react 6.3.1,
@tanstack/react-query 5.108.7, zustand 5.1.0, zod 4.6.7, @playwright/test 1.66.0, @types/react 19.3.4, @types/node 26.6.12.
Sources: https://react.dev/blog , https://nextjs.org/blog , https://nextjs.org/docs/app/guides/upgrading/version-16 ,
https://vite.dev/blog , https://zod.dev/v4/changelog , the TypeScript release notes, https://nodejs.org/en/about/previous-releases .

1. Update every `package.json` (`project/` and `solution/`) to caret ranges of the current versions. Check the peer dependencies
   with `npm view <pkg>@<version> peerDependencies`. If TypeScript 7 does not work with Next.js 16.5 or Vite 8, use the newest
   TypeScript 6 release and write the reason in `UPDATES.md`. Set `engines.node` to the active LTS line from nodejs.org.
2. Update `tsconfig.json` for the TypeScript version (removed or changed options).
3. Audit list:
   - React 19: `ref` as a prop (no `forwardRef`), `<Context>` as the provider, `use`, `useActionState`, `useOptimistic`,
     `useFormStatus`. React 19.2: `<Activity>`, `useEffectEvent`. React 19.3: read the blog post and state what is new.
   - React Compiler 1.0: correct the advice about `useMemo` / `useCallback` / `memo`.
   - Next.js 16: Turbopack is the default bundler, `params` / `searchParams` / `cookies()` / `headers()` are async, `middleware`
     became `proxy`, Cache Components and `"use cache"`, the removal of `next lint`. Read the version 16 upgrade guide.
   - Security: the React Server Components vulnerability CVE-2025-55182 (December 2025). State the fixed versions from the
     official advisory in `05-server-components`.
   - zod 4 API changes in `06-actions-forms` and `07-final`.
4. Verify on a scratch copy of each `project/` and `solution/`: `npm install`, then `npx tsc --noEmit`, then `npm run build`.
   Use one shared npm cache folder in your scratchpad. Delete `node_modules` after each module.

## angular — target Angular 22.3, image `node:24-slim`

Registry values on 2026-12-16: @angular/core 22.3.3, @angular/cli 22.3.2, @angular/build 22.3.2, rxjs 7.8.2, zone.js 0.16.4,
tslib 2.9.1, vitest 5.1.2, @playwright/test 1.66.0. Sources: https://angular.dev/reference/releases , https://angular.dev/events/v22 ,
https://blog.angular.dev/ , https://angular.dev/reference/versions (the supported TypeScript and Node.js versions),
https://angular.dev/update-guide .

1. The `package.json` files mix Angular 21 with TypeScript 5.6 and zone.js 0.14. That set never worked together. Move every module
   to Angular 22.3 with the TypeScript and Node.js versions from the version compatibility page.
2. The lessons name "Angular 19+", "Angular 21+", and "Angular 22+". Use "Angular 22" everywhere and state the version that
   introduced each feature.
3. Audit list (read the v20, v21, and v22 release posts first):
   - Zoneless change detection as the default: remove `zone.js` from the dependencies and from `angular.json` polyfills if the
     v22 documentation confirms it. Correct the text about `NgZone`.
   - The `@angular/build` application builder (not `@angular-devkit/build-angular`).
   - The default test runner (Vitest): correct `angular.json` and the test instructions.
   - Signals: `input()`, `output()`, `model()`, `linkedSignal`, `resource` / `httpResource`, `effect` rules, signal forms.
     State for each one whether it is stable in v22.
   - Templates: `@if` / `@for` / `@switch` / `@defer` / `@let`; the deprecation of `*ngIf` / `*ngFor`.
   - `inject()`; standalone as the default; file names without the `.component` suffix (the v20 style guide) - mention it, do not
     rename the files.
   - SSR: incremental hydration, the route-level render mode (`07-final`).
4. The `solution/` folders have only `src/`. The learner copies them over `project/`. Keep that design.
5. Verify on a scratch copy: for each module `npm install` in `project/`, `npx ng build`; then copy `solution/src` over the
   copy and run `npx ng build` again. Run the tests of `07-final` if they can run without a browser.

## clang — target ISO C23; documents only

1. Write the three missing `README.md` files from their `NOTES.md` with `README-WRITER.md`, then delete each `NOTES.md`:
   `02-os-and-systems/07-minishell`, `04-networking-security/07-hardening`, `04-networking-security/08-securefileserver`.
   Run `make test` in their `solution/` folders with the local gcc 14.2 and copy the real result into "Verification status".
2. Rewrite `clang/README.md` as a product catalog: one table for each part with the module, the level, the time, and what the
   buyer builds (read the header of each module `README.md`). No C# comparison. State the target: ISO C23 (ISO/IEC 9899:2024).
3. Currency audit: search the course for statements about compiler versions and C23 support (`rg -n "GCC 1[0-9]|Clang [12][0-9]|C2y|C23 support"`).
   Check them against https://gcc.gnu.org/releases.html , https://gcc.gnu.org/gcc-15/changes.html (C23 is the default C mode in
   GCC 15), the newest GCC release notes, and https://releases.llvm.org/ . Correct only wrong or old statements. Do not change code.
4. Write `clang/UPDATES.md` (same format) and update `clang/STATUS.md`.
