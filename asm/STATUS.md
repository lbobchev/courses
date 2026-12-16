# Assembly course status

Course: x86-64 assembly language for Linux. Assembler: GNU `as` (binutils), with `.intel_syntax noprefix` as the main syntax. The plan,
with the exact module list and the rules, is in `../_authoring/asm.md`. The depth setting is in `../_authoring/LITE.md`.

This course is **in progress**. A writer agent was stopped before it finished. The planning session did **not** run a full test sweep on
this course. Check every module with `make test` in its `solution/` folder before you trust it.

## Module state

| Module | Code | Lesson |
|--------|------|--------|
| 00-history | not started | — |
| 01-machine-model | present | `NOTES.md` (README not written) |
| 02-data-and-addressing | present | `NOTES.md` (README not written) |
| 03-arithmetic-and-flags | present (`project/`, `solution/`) | neither NOTES nor README yet |
| 04-control-flow | not started | — |
| 05-stack-and-calling-convention | not started | — |
| 06-syscalls-and-programs | not started | — |
| 07-reading-compiler-output | not started | — |
| 08-simd | not started | — |
| 09-debugging-and-security | not started | — |
| 10-other-architectures | not started | — |

## To do

1. Verify modules 01, 02, and 03 with `make test`.
2. Write the lesson for module 03, and the `README.md` for modules 01, 02, and 03.
3. Write the remaining modules (00, and 04 to 10) from `../_authoring/asm.md`.

## Tools on the build machine

`as`, `ld`, GCC 14, Clang 19, GDB, `objdump`, `readelf`. **Not** present: NASM, QEMU, and the AArch64 and RISC-V cross-compilers.
Module 10 compares other architectures; its non-x86 code is "NOT RUN" on this machine.
