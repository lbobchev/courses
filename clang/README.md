# Modern C: Learn-by-Doing Course Series

A project-based C curriculum for developers who want to write modern, safe C. The target standard is ISO C23 (ISO/IEC 9899:2024). Every build uses `-std=c23 -Wall -Wextra -Wpedantic`.

There are 44 modules in six parts. Each module is a complete lesson: theory, a starter project with tasks, a full solution, and automatic tests. You can buy and use each module alone.

Tested with: ISO C23; GCC 14.2 (the compiler that runs every `make test` in this series); Clang 19.1.7 for the modules that mark it; glibc 2.41; Linux 6.12 on x86-64. See `UPDATES.md` for the compiler versions that are current on 2026-12-16.

## What you need

- Experience in one programming language. The first part teaches C from the beginning.
- A Linux or POSIX environment. Most projects use POSIX and Linux system calls.
- GCC 14 or newer (older GCC 13 and Clang 18 work for some modules), GNU Make. Some modules also use GDB, Valgrind, Clang, or CMake. Each module lists its own tools in "Before you start".

## How each module works

```
module-name/
├── README.md      # Theory, tasks, tests, common mistakes, sources
├── project/       # Starter code with TODO(n) tasks; it builds, its tests fail
└── solution/      # Complete reference code; all tests pass
```

1. Read the `README.md` of the module.
2. Open `project/` and finish the `TODO(n)` tasks one by one.
3. Run `make test` in `project/`. The last line is `N passed, M failed`.
4. Compare with `solution/` when you are stuck, or to check your work.

Each `README.md` ends with a "Sources" section that lists the standards and manuals behind the lesson.

## Part 0: History (1 module)

| Module | Level | Time | What you get |
|--------|-------|------|--------------|
| [History of C](00-history/) | Beginner | 4-5 hours | A reading module. A time line of C from 1969 to C2y, a map of the design decisions behind known problems, and a list of lessons for C today. |

## Part 1: C Fundamentals (10 modules)

| Module | Level | Time | What you build |
|--------|-------|------|----------------|
| [01 Toolchain](01-c-fundamentals/01-toolchain/) | Beginner | 5-7 hours | A `hello` tool in three files with a Makefile. You learn the build pipeline, warning flags, and the debugger. |
| [02 Pointers](01-c-fundamentals/02-pointers/) | Beginner | 6-8 hours | Five pointer functions: swap, find the largest value, reverse a string, split a string, and free the result. |
| [03 Memory](01-c-fundamentals/03-memory/) | Beginner | 5-7 hours | `int_vector`, a growable array that checks overflow and survives out-of-memory. |
| [04 Strings](01-c-fundamentals/04-strings/) | Beginner | 6-8 hours | A safe string library: bounded copy and append, a strict integer parser, a trimmer, and a log formatter. |
| [05 Structs](01-c-fundamentals/05-structs/) | Intermediate | 6-8 hours | A parser for an Ethernet frame with an IPv4 header, with big-endian reads and the header checksum. |
| [06 Preprocessor](01-c-fundamentals/06-preprocessor/) | Intermediate | 5-7 hours | A compile-time logger with level macros set by `-DLOG_LEVEL=n`. |
| [07 File I/O](01-c-fundamentals/07-fileio/) | Beginner | 5-7 hours | A hex dump tool in the style of `hexdump -C`, and helpers that read a whole file. |
| [08 Multi-file projects](01-c-fundamentals/08-multifile/) | Intermediate | 5-7 hours | A word count tool with a static library, public and private headers, and a Makefile. |
| [09 Modern C23](01-c-fundamentals/09-modern-c23/) | Intermediate | 6-8 hours | A library with checked integer arithmetic, bit utilities, secret wiping, and other C23 features. |
| [10 Debug, sanitize, fuzz](01-c-fundamentals/10-debug-sanitize-fuzz/) | Intermediate | 6-8 hours | You find three planted faults in a binary parser with a debugger, sanitizers, and a fuzzer. |

## Part 2: OS and Systems Programming (7 modules)

| Module | Level | Time | What you build |
|--------|-------|------|----------------|
| [01 Processes](02-os-and-systems/01-processes/) | Intermediate | 5-7 hours | A process launcher with `fork` plus `execvp` and with `posix_spawnp`, with exact error reports. |
| [02 File descriptors](02-os-and-systems/02-filedescriptors/) | Intermediate | 4-6 hours | The `fdio` library (robust read and write, one-to-many copy, redirection) and a `tee` tool. |
| [03 Signals](02-os-and-systems/03-signals/) | Intermediate | 5-7 hours | The `sigutil` library: `sigaction` handlers, masks, `sigsuspend`, and `SIGCHLD` handling. |
| [04 Pipes](02-os-and-systems/04-pipes/) | Intermediate | 5-7 hours | The `pipeutil` library: capture command output and build pipelines with `pipe`, `fork`, and `dup2`. |
| [05 Shared memory](02-os-and-systems/05-sharedmem/) | Advanced | 6-8 hours | The `shmring` library: shared regions and a lock-free ring buffer, with a producer and a consumer. |
| [06 Threads](02-os-and-systems/06-threads/) | Advanced | 6-8 hours | A thread pool with a bounded task queue, mutexes, and condition variables. |
| [07 Mini shell](02-os-and-systems/07-minishell/) | Advanced | 8-10 hours | A shell with a tokenizer, a parser, pipelines, redirections, the built-ins `cd` and `exit`, and signal handling. |

## Part 3: Embedded C (7 modules)

| Module | Level | Time | What you build |
|--------|-------|------|----------------|
| [01 Bit operations](03-embedded/01-bitops/) | Beginner | 3-4 hours | CRC-32 in two ways (table and bit by bit) and a byte swap with `<stdbit.h>`. |
| [02 No malloc](03-embedded/02-nomalloc/) | Intermediate | 4-5 hours | A fixed ring buffer and a fixed-block memory pool with O(1) operations. |
| [03 Volatile](03-embedded/03-volatile/) | Intermediate | 3-4 hours | A polling driver for a simulated UART with memory-mapped registers. |
| [04 Linker](03-embedded/04-linker/) | Advanced | 5-6 hours | A bare-metal program with a linker script and start-up code. |
| [05 Interrupts](03-embedded/05-interrupts/) | Intermediate | 4-5 hours | A simulated interrupt controller with priorities, masking, and nesting. |
| [06 Sensor](03-embedded/06-sensor/) | Intermediate | 4-5 hours | A temperature sensor driver on a simulated I2C bus with CRC-8 frames. |
| [07 State machines](03-embedded/07-state-machines/) | Intermediate | 5-6 hours | A table-driven event engine with timers, and a simulated kettle that uses it. |

## Part 4: Networking and Security (8 modules)

The security modules are a defensive learning lab. Each exploit-related module has a notice at the top: the lab is for authorized, local use only. The attack scripts and requests run only against the lab programs that the module ships.

| Module | Level | Time | What you build |
|--------|-------|------|----------------|
| [01 Sockets](04-networking-security/01-sockets/) | Intermediate | 5-6 hours | A network library and a robust TCP echo server and client for IPv4 and IPv6. |
| [02 HTTP](04-networking-security/02-http/) | Intermediate | 6-8 hours | A static-file HTTP/1.1 server with a strict parser and keep-alive. |
| [03 Server architectures](04-networking-security/03-serverarch/) | Advanced | 8-10 hours | Four chat servers: `fork`, `select`, `poll`, and `epoll`. |
| [04 Buffer overflow](04-networking-security/04-bufferoverflow/) | Advanced | 4-5 hours | You study a stack overflow in a lab program, then you fix it. |
| [05 Format string](04-networking-security/05-formatstring/) | Advanced | 4-5 hours | You study a format string bug in a lab program, then you apply the one-line fix. |
| [06 Heap bugs](04-networking-security/06-heapexploit/) | Intermediate | 4-5 hours | A bounds-checked heap buffer library, and fixes for use after free, double free, and heap overflow. |
| [07 Hardening](04-networking-security/07-hardening/) | Intermediate | 4-5 hours | One lab program in three builds (no defenses, canary only, fully hardened), a checksec-style check with `readelf` and `objdump`, and two bounded input functions. |
| [08 Secure file server](04-networking-security/08-securefileserver/) | Advanced | 6-8 hours | A file server that stays in its directory with `openat2` and `RESOLVE_BENEATH`, a fallback path walk, and a safe URL decoder. |

## Part 5: Modern C Practice (11 modules)

| Module | Level | Time | What you build |
|--------|-------|------|----------------|
| [01 Undefined behavior](05-modern-c-practice/01-undefined-behavior/) | Intermediate | 4-5 hours | You find and fix eight planted undefined-behavior bugs with UBSan. |
| [02 Integers and types](05-modern-c-practice/02-integers-and-types/) | Intermediate | 4-5 hours | A library of checked math helpers, and a study of integer promotion, `_BitInt`, and floating point. |
| [03 API design and ownership](05-modern-c-practice/03-api-design-ownership/) | Intermediate | 5-6 hours | A key-value store `kv` with an opaque handle and clear ownership and error rules. |
| [04 Generic programming](05-modern-c-practice/04-generic-programming/) | Intermediate | 5-6 hours | A toolbox of generic code with `_Generic`, macros, and `void *` containers. |
| [05 Concurrency](05-modern-c-practice/05-concurrency/) | Advanced | 6-8 hours | Five concurrent components with threads, atomics, and the memory model. |
| [06 Strings and Unicode](05-modern-c-practice/06-strings-and-unicode/) | Intermediate | 5-6 hours | Two libraries for UTF-8 and Unicode text. |
| [07 Build and tooling](05-modern-c-practice/07-build-and-tooling/) | Intermediate | 5-6 hours | You convert the `textstat` project from a hand-written makefile to CMake, with analyzers and CI. |
| [08 Testing and quality](05-modern-c-practice/08-testing-and-quality/) | Intermediate | 5-6 hours | Unit tests, seams, coverage, and fuzzing for a sensor monitor. |
| [09 Secure coding](05-modern-c-practice/09-secure-coding/) | Advanced | 6-8 hours | You audit and fix a request parser with eight planted security bugs, under ASan and UBSan. |
| [10 Performance](05-modern-c-practice/10-performance/) | Advanced | 5-7 hours | You speed up five routines and learn to measure, with cache, branch, and optimizer effects. |
| [11 Portability and standards](05-modern-c-practice/11-portability-and-standards/) | Intermediate | 4-6 hours | A portable library `port` for Linux, macOS, and Windows, with feature detection and C11, C17, and C23 modes. |

## Course status and updates

- `STATUS.md` lists the state of every module and the open points.
- `UPDATES.md` lists the compiler-version audit of 2026-12-16 and its sources.
