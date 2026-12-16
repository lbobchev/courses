# Handoff: courses repository

This file tells the next person, or the next Claude session, the state of the work and the plan. The goal of the current work is a set of
programming course modules. Each module is sold alone to a general developer.

## Read these first

- `_authoring/STANDARD.md` — the rules every module follows (folder layout, `NOTES.md` format, code rules, the comment rule).
- `_authoring/LITE.md` — the depth setting in use now: about 300 lines of theory per module, no web read for each fact.
- `_authoring/README-WRITER.md` — how a module's `NOTES.md` becomes its `README.md`.
- `_authoring/clang-*.md`, `_authoring/asm.md`, `_authoring/shell.md` — the per-course plan with the exact module list.

A finished module has: `README.md` (the lesson and the product page), `project/` (starter code with `TODO(n)` tasks and tests that
fail until the tasks are done), and `solution/` (the complete code, all tests pass). A module in progress may still have a `NOTES.md`
(the draft of the lesson) in place of the `README.md`.

## Course state

| Course | Target | State |
|--------|--------|-------|
| `clang` (C) | ISO C23 | Code finished and tested. Three `README.md` files still to write. Catalog `README.md` still C#-style. |
| `asm` (x86-64 assembly) | x86-64 Linux, GNU `as` | Started. 3 of 11 modules have code. 2 have `NOTES.md`. Not tested in a full sweep. |
| `shell` (Linux command line for coding agents) | GNU/Linux, bash 5.2 | Started. 1 of 10 modules. Not tested in a full sweep. |
| `go`, `rust`, `python`, `react`, `angular` | — | Not changed. Still written for C# developers. See "Dropped scope". |

See `clang/STATUS.md`, `asm/STATUS.md`, and `shell/STATUS.md` for the detail of each course.

## How the C course was built, and how to continue

1. A planning session wrote the per-course spec in `_authoring/`.
2. One writer agent per course part wrote the code, the tests, and the `NOTES.md`. The model was Claude Sonnet.
3. A cheaper model (Claude Haiku) turned each `NOTES.md` into a `README.md`.
4. The planning session ran the tests, fixed the problems, and is the only one that commits.

To continue, do the same: write the missing `NOTES.md`, run `make test` in the `solution/` folder, then write the `README.md`.

## Verification

- The C course passed a full sweep: all 43 code modules build, every `solution/` passes `make test` (about 14,434 checks together),
  the starters build, and the solutions give no compiler warnings.
- The local tools are GCC 14.2, Clang 19, GNU Make, GDB, and Valgrind. There is no cross-compiler, no QEMU, and no NASM.
  A check that needs a tool that is not present is marked "NOT RUN" in the module.

## Dropped scope

The first plan updated all seven courses. The owner then chose to focus on C only. The `go`, `rust`, `python`, `react`, and
`angular` folders were restored to their earlier state and were not changed. A later plan can update them with the same method.

## Next steps

1. Write the 3 missing C `README.md` files (see `clang/STATUS.md`).
2. Rewrite `clang/README.md` as a product catalog for the modules, with no C# comparison.
3. Finish the `asm` and `shell` courses to the same standard.
4. Update the five other language courses, or remove them, as the owner decides.

## Sources

The facts in the course modules carry their own sources, in a "Sources" section in each `README.md`. The target versions and the
history facts were checked against official pages; those URLs are listed in the modules that use them.
