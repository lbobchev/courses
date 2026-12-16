# Handoff: courses repository

This file tells the next person, or the next Claude session, the state of the work and the plan. The repository holds course
modules for software developers. Each module is sold alone. Last update of this file: 2026-12-16.

## Read these first

- `README.md` — the list of the courses.
- `_authoring/STANDARD.md` — the rules every module follows (folder layout, lesson format, code rules, the comment rule).
- `_authoring/WAVE-2026-12.md` — the rules of the December 2026 work. It overrides `STANDARD.md` and `LITE.md` where they differ:
  every fact about a version or a standard needs a source that was read, and the writer writes the final `README.md` directly.
- `_authoring/README-WRITER.md` — the layout of a module `README.md`.
- `_authoring/<course>.md` — the plan of each course with the exact module list (`clang-*.md`, `asm.md`, `shell.md`,
  `networking.md`, `security.md`, `cloud.md`, `ai-native.md`).
- `_authoring/updates-2026-12.md` — the plan of the currency update of the older language courses.
- `<course>/STATUS.md` — the detail of each course: the test result of each module, the checks that did not run, the facts that
  are not confirmed, and the open points.
- `<course>/UPDATES.md` (in `go`, `rust`, `python`, `react`, `angular`, `clang`) — each change of the currency update, with the
  reason and the source.

A finished module has: `README.md` (the lesson and the product page, with a `Sources` section at the end), `project/` (starter code
with `TODO(n)` tasks and tests that fail until the tasks are done), and `solution/` (the complete code, all tests pass).

## Course state

| Course | Target | Modules | State |
|--------|--------|---------|-------|
| `clang` (C) | ISO C23 | 44 | Complete. The 3 missing lessons and the catalog are written. |
| `asm` (x86-64 assembly) | x86-64 Linux, GNU `as` | 11 | Complete. 10 code modules pass 210 checks. |
| `shell` (command line for coding agents) | GNU/Linux, bash 5.2 | 10 | Complete. 10 code modules pass 166 checks. |
| `networking` (new) | current IETF RFCs, Python standard library | 11 | Complete. 10 code modules pass 501 checks. |
| `security` (new) | OWASP Top 10:2025, ASVS 5.0, NIST, CIS, CWE | 21 | Complete. 21 code modules pass 965 checks. |
| `cloud` (new) | CNCF, Twelve-Factor, OCI, Kubernetes, OpenTelemetry, SLSA, FinOps | 12 | Complete. 11 code modules pass 406 checks. |
| `ai-native` (new) | Claude API with `claude-opus-5-5`, Claude Code, MCP, OWASP LLM lists | 12 | Complete. 11 code modules pass 656 checks. |
| `go` | Go 1.27 | 8 | Updated. Written for C# developers (owner decision). |
| `rust` | Rust 1.100, edition 2024 | 8 | Updated. Written for C# developers (owner decision). |
| `python` | Python 3.15 | 8 | Updated. Written for C# developers (owner decision). |
| `react` | React 19.3, Next.js 16.5, Vite 8, TypeScript 7 | 7 | Updated. Written for C# developers (owner decision). |
| `angular` | Angular 22.3, TypeScript 6.0 | 7 | Updated. Written for C# developers (owner decision). |

## What the December 2026 work did

1. **Currency update of `go`, `rust`, `python`, `react`, `angular`.** Version pins, build files, removed or deprecated APIs, and old
   idioms now match the target versions. Each changed lesson has a `Sources` section. Each course has an `UPDATES.md` with one row
   for each change. The update also repaired old defects that it found:
   - `rust/02-ownership/project` did not build.
   - `python/07-metaclasses` raised `IndentationError`; `python/02-types-testing` had a wrong expected total and a missing data file.
   - `react/06-actions-forms` and `react/07-final` imported `useFormStatus` from the wrong package; five React starters did not compile.
   - The Angular `package.json` files mixed versions that never worked together; the starters of modules 04 to 07 did not build;
     `angular/07-final` had no working server-side rendering entry.
2. **`clang`.** The 3 missing `README.md` files are written from their `NOTES.md`. `clang/README.md` is a product catalog with no
   C# comparison. `clang/UPDATES.md` records the audit of the compiler statements.
3. **`asm` and `shell`.** The courses that an earlier session started are complete (all modules of `_authoring/asm.md` and
   `_authoring/shell.md`).
4. **Four new courses:** `networking`, `security`, `cloud`, `ai-native`. Each module follows the newest standard that its topic has,
   and names the standard, the version, and the source.

## How the work was done, and how to continue

1. A planning session (Claude Fable 5.2) analyzed the repository, checked the current versions and standards, and wrote the plans
   in `_authoring/`.
2. Writer agents (Claude Sonnet), one for each course part, wrote the code, the tests, and the lessons. 27 agents ran in parallel.
   Each agent changed only its own folders and ran no git command that changes state.
3. The planning session ran the test sweeps, reviewed samples, corrected differences between modules, and is the only one that commits.

To continue, use the same method: write or update the plan in `_authoring/`, give one course part to one writer, then run the sweep.

## Verification (2026-12-16)

- **Sweep on the build machine** (`asm`, `shell`, `networking`, `security`, `cloud`, `ai-native`): 73 code modules and 4 reading
  modules. Every `solution/` passes `make test` (2904 checks together). Every starter builds and fails its tests. The test folders of
  `project/` and `solution/` are identical. 0 modules with problems.
- **Python 3.15** (the `python:3.15-slim` image, no network): 49 of the 50 Python modules pass. The exception is
  `security/03-os-security/02-process-isolation`: the image has no C compiler for its helper. It passes on the build machine.
- **`go`:** the 8 solutions build and run with Go 1.27.5 (the `golang:1.27` image); `go vet`, `gofmt -l`, and `go fix -diff` print nothing.
- **`rust`:** the 16 crates build with Rust 1.100.1 (the `rust:1.100` image); the solutions pass `cargo clippy -- -D warnings`.
- **`python`:** the solutions run on Python 3.15.3; `pytest` in `02-types-testing` gives `11 passed`; the FastAPI apps answer through `TestClient`.
- **`react`:** the 14 `project/` and `solution/` folders pass `npx tsc --noEmit` and `npm run build` on Node.js 24.17.
- **`angular`:** the 7 starters and the 7 solutions build with `ng build`; `ng test` in `07-final` gives 1 passed; the server-side
  rendering server of `07-final` answers HTTP 200.
- **`clang`:** `make test` passes in the 3 modules that got a new lesson. The full C sweep of the earlier session was not repeated.

## Build machine

Local: gcc 14.2, GNU binutils, GNU Make 4.4, go 1.24.4, python 3.13.5 (with PyYAML 6.0.3), node 24.17 / npm 11.13, bash 5.2, git 2.47,
`jq`, `rg`, `curl`, OpenSSL 3.5.4, Docker 29.4. `awk` is mawk 1.3.4, so the shell lessons use POSIX awk only.

Not present: clang, cmake, gdb, valgrind, a Rust toolchain, nasm, QEMU, cross-compilers, shellcheck, bats, strace, kubectl, helm,
terraform, `dig`, `nc`, tcpdump, browser binaries for Playwright.

Docker gives the target toolchains: `golang:1.27`, `rust:1.100`, `python:3.15-slim`, `node:24-slim`, `gcc:15`. This network changes
TLS certificates, so `npm install` and `pip install` fail inside a container. Install on the host and mount the result, or mount the
host certificate bundle.

## Decisions made

- **2026-12-16, C# framing:** the owner keeps the "for C# engineers" framing of `go`, `rust`, `python`, `react`, and `angular`.
  Hard rule 1 of `STANDARD.md` (no C# references) does not apply to these five courses. It applies to all other courses.

## Open work

### Decisions for the owner

1. **Go starters.** The `go/*/project` starters do not compile until the learner does the tasks (unused imports, missing types).
   `STANDARD.md` says that a starter must build. The update did not change this design.
2. **Live Claude API examples.** Each `ai-native` module that calls the API ships a `live_demo.py` for `claude-opus-5-5`. No live
   call ran, because a call needs credentials and costs money. Run them one time with an account before the modules are sold.

### Work that a next session can do

1. **Facts marked "not confirmed".** Some writers could not open an official page (for example iso.org, atlas.mitre.org, gnu.org,
   cisa.gov, some long Kubernetes pages). Each such fact has the words "not confirmed" in the `Sources` section of its module. Each
   `STATUS.md` lists the main ones. Read the official page and remove the mark, or correct the fact.
2. **Checks that did not run.** Each module lists them under "Verification status" with `NOT RUN`. The main groups: Playwright
   tests (`react`, `angular`); clang, cmake, gdb, and valgrind (`clang`, `asm`); AArch64 and RISC-V code (`asm/10`); Docker builds
   and a Kubernetes cluster (`cloud`, `security/03-os-security/04`); terraform, OPA, and cosign (`cloud`); Bandit, Ruff, and
   govulncheck (`security`); `claude -p` pipelines and `claude mcp add` (`ai-native`).
3. **Style pass.** The lessons follow ASD-STE100 Simplified Technical English, but no second reader checked the sentence lengths.
4. **Lesson length.** A few `README.md` files are outside the 300 to 450 line range (for example `cloud/03-kubernetes-workloads`
   with 555 lines). The `STATUS.md` files list them.
5. **Tests for the five older language courses.** Only `python/02-types-testing` and `angular/07-final` have tests. The other
   modules are checked by a build and a run only.
6. **Type and lint findings in old Python code.** `mypy --strict` still reports errors in `python/05-dunders-match` and
   `python/07-metaclasses`.
7. **`angular/07-final`.** Its lesson still lists WebSocket and Playwright features that the solution does not have.
8. **Full C sweep.** Repeat the sweep of all 43 C code modules on a machine that has clang, cmake, gdb, and valgrind.

### Facts that change fast (check them again before each release)

- Tool versions: Go, Rust, Python, Node.js, React, Next.js, Angular, TypeScript (Angular 22 accepts TypeScript 6.0 only; React and
  Next.js use TypeScript 7).
- The Claude API: model ids, prices, and request rules for `claude-opus-5-5` (`ai-native`; the price table is a data file with a date).
- The Model Context Protocol: `ai-native/07` implements revision 2026-07-28, which has no `initialize` handshake; the server also
  answers the older handshake of revision 2025-11-25.
- IETF: RFC 9846 (July 2026) replaced RFC 8446 for TLS 1.3. Several drafts that the lessons name are not RFCs yet (Happy Eyeballs
  version 3, rate-limit headers, OAuth 2.1, the cookie specification update).
- OWASP: the Top 10:2025, the Top 10 for LLM Applications 2025, and the Top 10 for Agentic Applications 2026.
- Kubernetes (1.38 on the check date), the Gateway API, OpenTelemetry semantic conventions for generative AI (status "Development"),
  SLSA 1.2, CycloneDX 1.7, FOCUS 1.5, the EU Cyber Resilience Act dates.

## Sources

The facts in a module carry their own sources, in the `Sources` section of its `README.md`, with the date of the check. The changes
of the currency update carry their sources in the `UPDATES.md` of each course.
