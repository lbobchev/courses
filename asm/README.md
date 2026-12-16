# Assembly Language for x86-64 Linux: Learn-by-Doing Course

A project-based course on x86-64 assembly language for Linux. You write assembly functions that C code calls, and you write whole programs that talk to the kernel without a C library.

The course is for developers who want to read compiler output, debug a crash, understand the stack and the calling convention, and see how defenses such as the stack canary and NX work.

The assembler is GNU `as` with the Intel syntax (`.intel_syntax noprefix`).

Tested with: GNU as, ld, objdump, readelf (binutils) 2.44; GCC 14.2 with `-std=c23`; GNU Make 4.4; x86-64 Linux (kernel 6.x, Debian). The AArch64 and RISC-V code in module 10 was not assembled on the build machine.

## What you need

- Experience in one programming language. Basic C helps, because the C test drivers call your assembly functions.
- An x86-64 Linux or WSL2 environment. Module 08 needs a CPU with AVX2 for the AVX2 path.
- GNU binutils (`as`, `ld`, `objdump`, `readelf`), GCC 14 or newer, and GNU Make. Module 09 uses `gdb` and module 06 mentions `strace`; each module lists its own tools.

## How each module works

```
module-name/
├── README.md      # Theory, tasks, tests, common mistakes, sources
├── project/       # Starter code with TODO(n) tasks; it builds, its tests fail
└── solution/      # Complete reference code; all tests pass
```

1. Read the `README.md` of the module.
2. Open `project/` and finish the `TODO(n)` tasks one by one.
3. Run `make test` in `project/`. The last result line is `N passed, M failed`.
4. Compare with `solution/` when you are stuck, or to check your work.

Reading modules (the number 00 in some courses) have no `project/` and no `solution/`. You can buy and use each module alone.

## Modules (11 modules)

| Module | Level | Time | What you build |
|--------|-------|------|----------------|
| [A Short History of Assembly Language and the x86 Family](00-history/) | Beginner | 1-2 hours (reading module, no code) | A reading module. A history of assembly language and the x86 family from the first stored-program computers to x86-64. |
| [The Machine Model: CPU, Registers, Memory, and Your First Program](01-machine-model/) | Beginner | 3-4 hours | Three small programs without the C library that return a number as the exit status, built with `as` and `ld` and read with `objdump`. |
| [Data and Addressing: Memory, Sizes, and Address Modes](02-data-and-addressing/) | Beginner | 4-5 hours | Five assembly functions: sum 64-bit and 32-bit arrays, copy bytes, read a big-endian 32-bit number, and increment a counter in `.data`. |
| [Arithmetic and Flags: Integer Math, Overflow, and Bit Operations](03-arithmetic-and-flags/) | Beginner to Intermediate | 4-5 hours | Five assembly functions for integer math with overflow and carry reports, and bit operations. |
| [Control Flow: Compare, Jump, Loop, and Switch in Assembly](04-control-flow/) | Beginner to Intermediate | 4-5 hours | Six assembly functions with compare, jump, loop, and switch: string functions, signed and unsigned compare, and more. |
| [The Stack and the Calling Convention: Functions in x86-64 Assembly](05-stack-and-calling-convention/) | Intermediate | 5-6 hours | Five assembly functions that call and are called by C, with recursion and a seventh argument on the stack. |
| [System Calls and Whole Programs: Talk to Linux Without libc](06-syscalls-and-programs/) | Intermediate | 4-5 hours | `mycat`, a clone of `cat` that has no C library and talks to the Linux kernel with the `syscall` instruction. |
| [Reading Compiler Output: What gcc Does With Your C Code](07-reading-compiler-output/) | Intermediate | 4-5 hours | Five hand-written assembly functions from the gcc output of C functions at two optimization levels, and nine written answers. |
| [SIMD: Process Many Values With One Instruction](08-simd/) | Advanced | 5-6 hours | A CPU feature check with `cpuid`, SSE2 and AVX2 array code, and a dispatcher that picks AVX2 or a scalar loop. |
| [Debugging and Defending Assembly: gdb, Crashes, and Stack Protection](09-debugging-and-security/) | Advanced | 5-6 hours | Repairs for four faulty assembly functions, with a study of crashes, stack layout, canary, NX, ASLR, PIE, and CET. |
| [Other Architectures: AArch64 and RISC-V Next to x86-64](10-other-architectures/) | Intermediate | 4-5 hours | Four functions written in x86-64 from AArch64 and RISC-V code, and a small `ok` program for each of AArch64 and RISC-V. |

## Course layout

```
asm/
├── 00-history/
├── 01-machine-model/
├── 02-data-and-addressing/
├── 03-arithmetic-and-flags/
├── 04-control-flow/
├── 05-stack-and-calling-convention/
├── 06-syscalls-and-programs/
├── 07-reading-compiler-output/
├── 08-simd/
├── 09-debugging-and-security/
├── 10-other-architectures/
├── README.md      # This catalog
└── STATUS.md      # State, checks not run, open points
```

## Standards and sources

- System V AMD64 ABI (calling convention, stack alignment, red zone, callee-saved registers).
- GNU binutils 2.44 (`as`, `ld`, `objdump`, `readelf`).
- Linux system call interface (`syscall(2)`, `syscall_64.tbl`).
- AAPCS64 (Arm 64-bit procedure call standard) and the RISC-V psABI calling convention, in module 10.
- Linux kernel documentation for the user shadow stack (CET), in module 09.
- GCC 14.2 and ISO C23 for the C test drivers.

Each module lists its sources in its own `Sources` section, with the date of the check.

## Course status

`STATUS.md` lists the state of every module, the checks that were not run, and the open points.
