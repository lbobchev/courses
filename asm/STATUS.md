# Assembly course status

Target: x86-64 assembly language for Linux with GNU `as` (Intel syntax). Build flags for the C drivers: `-std=c23 -Wall -Wextra -Wpedantic`. Test command in each folder: `make test`.
Date of this status: 2026-12-16. The main session ran a full sweep on the host: 10 code modules and 1 reading module, 210 checks that passed in the `solution/` folders, and 0 modules with problems.
In each module, the starter builds and its tests fail, as designed. The test folders of `project/` and `solution/` are the same.

## Modules

Done = `README.md`, `project/`, and `solution/` are present, the solution passes all tests, and the starter fails its tests.

| Module | State | solution make test | starter make test | Python 3.15 |
|--------|-------|--------------------|-------------------|-------------|
| 00-history | Done (reading) | n/a | n/a | n/a |
| 01-machine-model | Done | 3 passed, 0 failed | 0 passed, 3 failed (exit 2, expected) | n/a |
| 02-data-and-addressing | Done | 13 passed, 0 failed | 4 passed, 9 failed (exit 2, expected) | n/a |
| 03-arithmetic-and-flags | Done | 24 passed, 0 failed | 1 passed, 23 failed (exit 2, expected) | n/a |
| 04-control-flow | Done | 39 passed, 0 failed | 9 passed, 30 failed (exit 2, expected) | n/a |
| 05-stack-and-calling-convention | Done | 28 passed, 0 failed | 4 passed, 24 failed (exit 2, expected) | n/a |
| 06-syscalls-and-programs | Done | 16 passed, 0 failed | 4 passed, 12 failed (exit 2, expected) | n/a |
| 07-reading-compiler-output | Done | 32 passed, 0 failed | 4 passed, 28 failed (exit 2, expected) | n/a |
| 08-simd | Done | 12 passed, 0 failed | 2 passed, 10 failed (exit 2, expected) | n/a |
| 09-debugging-and-security | Done | 25 passed, 0 failed | 18 passed, 7 failed (exit 2, expected) | n/a |
| 10-other-architectures | Done | 18 passed, 0 failed | 3 passed, 15 failed (exit 2, expected) | n/a |

The starter column shows the numbers of the sweep. The exit code 2 of a failing starter is expected. On Python 3.15 the sweep ran the `solution/` folders in Docker with `--network none`. "n/a" means that the sweep did not run that module on Python 3.15.

## Not run

These checks need a tool or an account that the build machine does not have. The modules mark them as NOT RUN.

- gdb (not installed):
  - Every gdb session in modules 01, 02, 05, and 09 is marked NOT RUN. The tests of module 09 check the repaired functions and the hardening flags only.
- strace (not installed):
  - Module 06 names `strace` in its text; no test uses it.
- A cross toolchain or QEMU (not installed):
  - The AArch64 and RISC-V code in module 10 was never assembled. The tests check the text and assemble it only if the tools exist (otherwise `SKIP`).
- Special hardware:
  - Module 08: no CPU without AVX2. The scalar path ran through the `simd_force_off` hook; the no-AVX2 `SKIP` line did not run.
  - Modules 04 and 09: no CPU or kernel with CET (the `notrack jmp` and shadow stack checks).
  - Module 08: the intrinsics example in the README was not compiled.
- clang and Compiler Explorer:
  - Module 07 shows gcc 14.2 output only.
- Not tested on purpose:
  - SIGFPE for a division by zero and for `INT64_MIN / -1` (modules 03 and 04).

## Not confirmed

The writers could not check these facts on an official page. The module READMEs mark them "not confirmed".

- 00-history: the EDSAC log, the 8086, 80386, and ARM1 dates, the RISC-V 2010 start, and the end of x86S come from search summaries only.
- 00-history: the status of APX and AVX10 and the dates of the SIMD extensions.
- 01 to 05: flag effects of instructions and `notrack` rest on author knowledge (the Intel SDM was not read).
- 07 to 10: the Intel SDM, the Arm Architecture Reference Manual, the RISC-V ISA manual, the gdb manual, and the binutils manuals were not read.
- 09: the claim that many distributions enable the strong stack protector by default.
- 09: the Linux version in which the user shadow stack appeared.
- The AMD Architecture Programmer's Manual has no verified URL, so the READMEs do not link it.
- The System V x86-64 ABI PDF could not be read as text by one writer; another writer read it in full.

## Open points

README length (the limit is 300 to 450 lines, from the sweep):

- `asm/05-stack-and-calling-convention`: 452 lines (over 450).
- `asm/07-reading-compiler-output`: 451 lines (over 450).
- `asm/09-debugging-and-security`: 458 lines (over 450).


Next steps for the owner:

1. Install `gdb` and run the gdb sessions of modules 01, 02, 05, and 09. Remove the NOT RUN marks that pass.
2. Assemble module 10 with an AArch64 and a RISC-V cross toolchain, or run it under QEMU.
3. Check the open facts from the Intel SDM and the binutils manuals.
4. Shorten the READMEs that are over 450 lines.

## Tools on the build machine

- Present: gcc 14.2 (supports `-std=c23`), GNU binutils (`as`, `ld`, `objdump`, `readelf`), GNU Make 4.4, Go 1.24.4, Python 3.13.5 (with `sqlite3`, `ssl`, PyYAML 6.0.3), Node.js 24.17 and npm 11.13, bash 5.2, git 2.47, `jq` 1.7, `rg` 14, `curl` 8.14, OpenSSL 3.5.4, `ss`, Docker 29.4. `awk` is mawk 1.3.4.
- Not present: clang, cmake, gdb, valgrind, rustc and cargo, nasm, shellcheck, bats, strace, the `sqlite3` command, `yq`, `tree`, `fd`, `kubectl`, `helm`, `terraform`, `nc`, `dig`, `tshark`.
- Docker images on the machine: `golang:1.27`, `rust:1.100`, `python:3.15-slim`, `node:24-slim`, `node:26-slim`, `gcc:15`, and `python:3.13-slim` (pulled by one writer). The `python:3.15-slim` image has no `make` and no C compiler; the writers ran `python3 tests/run_tests.py` in it.
