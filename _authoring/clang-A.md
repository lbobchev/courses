# Course spec: C, part A (folders clang/01-c-fundamentals and clang/02-os-and-systems)
Read STANDARD.md first. Course root: /home/lbobc/dev/courses/clang. Only touch 01-c-fundamentals/ and 02-os-and-systems/.

Target: ISO C23 (ISO/IEC 9899:2024). GCC 15+ uses gnu23 by default. Build flags for every module:
`-std=c23 -Wall -Wextra -Wpedantic -g` (+ `-D_POSIX_C_SOURCE=200809L` or `_GNU_SOURCE` in the source where POSIX/GNU APIs are needed).
Each project/ and solution/ has a Makefile with targets: `all`, `test`, `clean`, `asan` (build with -fsanitize=address,undefined and run tests).
Test command (both folders): `make test`. Tests: a small self-contained test file `tests/test_<name>.c` with a tiny CHECK macro
(no external framework) or, for programs that are CLI tools, a `tests/run.sh` that compares output; prints "N passed, M failed", exit code != 0 on failure.
Use C23 idioms where natural: `nullptr`, `bool`/`true`/`false` keywords, `[[nodiscard]]`, `constexpr` objects, `typeof`, `static_assert` without message, `<stdckdint.h>` checked arithmetic, digit separators (1'000'000), `#embed` only where it fits.

Modules (keep the folder names unless shown):
- 01-c-fundamentals/01-toolchain: compile pipeline, gcc/clang flags, gdb. Project hello + a small arg parser so there is something to test.
- 02-pointers, 03-memory (ADD a test harness: tests push 1000 ints, read back, destroy; valgrind/asan clean), 04-strings, 05-structs, 06-preprocessor
  (fix: variadic macros must accept zero extra args, use __VA_OPT__ (C23)), 07-fileio, 08-multifile (static lib + Makefile).
- NEW 01-c-fundamentals/09-modern-c23: tour of C23 (nullptr, constexpr, typeof/typeof_unqual, auto type inference for objects, [[attributes]],
  stdckdint.h, stdbit.h, #embed, _BitInt, enum underlying type, unreachable(), memset_explicit). Project: a "safe integer + bit utils" mini-library with tests.
- NEW 01-c-fundamentals/10-debug-sanitize-fuzz: ASan, UBSan, valgrind, gdb watchpoints, a libFuzzer harness with clang (-fsanitize=fuzzer) on a small parser
  with a planted bug the learner finds and fixes. Test target runs the unit tests; fuzzing is a documented manual step (fuzz for 30 s).
- 02-os-and-systems/01-processes .. 07-minishell: keep projects; modernize (C23, error handling, posix_spawn mention in 01). Add tests for each
  (for 03-signals and 07-minishell use run.sh with scripted input). The two `_GNU_SOURCE redefined` warnings must go (define it only in the source, not on the command line).

Known bugs to fix: 06-preprocessor solution pedantic warning on zero variadic args; 03-memory has no test program; remove all C# text.
Report file: reports/clang-A.md
