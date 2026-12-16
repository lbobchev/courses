# C course status

Target standard: ISO C23 (ISO/IEC 9899:2024). Build flags: `-std=c23 -Wall -Wextra -Wpedantic -g`. Test command in each folder:
`make test`. The planning session ran a full sweep: all code modules build, every `solution/` passes its tests (about 14,434 checks
together), the starters build, and the solutions give no compiler warnings.

## Parts and modules

Done = `README.md`, `project/`, `solution/` all present and the tests pass. NOTES = the lesson draft (`NOTES.md`) is there but the
`README.md` is not written yet.

### 00-history — The history of C: what went wrong, why, and when
A reading module. No code. State: **Done** (`README.md` present).

### 01-c-fundamentals (10 modules) — State: **all Done**
01-toolchain, 02-pointers, 03-memory, 04-strings, 05-structs, 06-preprocessor, 07-fileio, 08-multifile,
09-modern-c23, 10-debug-sanitize-fuzz.

### 02-os-and-systems (7 modules)
01-processes, 02-filedescriptors, 03-signals, 04-pipes, 05-sharedmem, 06-threads: **Done**.
07-minishell: code and tests Done, **README still to write** (`NOTES.md` present).

### 03-embedded (7 modules) — State: **all Done**
01-bitops, 02-nomalloc, 03-volatile, 04-linker, 05-interrupts, 06-sensor, 07-state-machines.

### 04-networking-security (8 modules)
01-sockets, 02-http, 03-serverarch, 04-bufferoverflow, 05-formatstring, 06-heapexploit: **Done**.
07-hardening, 08-securefileserver: code and tests Done, **README still to write** (`NOTES.md` present).

The security modules (04, 05, 06, 07, 08) are a learning lab. The exploit scripts run only against the local lab programs that the
course ships. Each such module has a notice at the top that says the lab is for authorized, local use only.

### 05-modern-c-practice (11 modules) — State: **all Done**
01-undefined-behavior, 02-integers-and-types, 03-api-design-ownership, 04-generic-programming, 05-concurrency,
06-strings-and-unicode, 07-build-and-tooling, 08-testing-and-quality, 09-secure-coding, 10-performance, 11-portability-and-standards.

## To do

1. Write `README.md` for `02-os-and-systems/07-minishell`, `04-networking-security/07-hardening`, and
   `04-networking-security/08-securefileserver` from their `NOTES.md`. Follow `_authoring/README-WRITER.md`.
2. Rewrite this part's catalog `clang/README.md`: it still compares C with C#. Make it a product list of the modules, with the level,
   the time, and the outcomes of each module, for a general developer.

## Known open points (recorded, not blocking)

- `05-modern-c-practice/07-build-and-tooling` tests through CMake and `ctest` (`make test` wraps them). It needs CMake, which is
  present on the build machine. All 5 of its CMake tests pass.
- Several modules mark "NOT RUN" for checks that need a tool that is not on the build machine (a cross-compiler, QEMU, or a second
  operating system). Each such line stays in the module so the reader knows.
- `07-hardening` has no working Python exploit script. A safety check stopped that step. The module shows the bugs through sanitizer
  reports and lab crashes, and its tests check the defenses. The owner can decide whether to add exploit scripts later.
