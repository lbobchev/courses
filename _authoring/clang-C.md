# Course spec: C, part C — NEW folder clang/05-modern-c-practice
Read STANDARD.md first. Course root: /home/lbobc/dev/courses/clang. Only create/touch clang/05-modern-c-practice/.
The user's goal: the C course must contain EVERY detail of how to write modern C programs. Depth matters more than brevity:
each NOTES.md theory outline must be thorough (expect 600-1200 lines per NOTES.md), with correct, compilable snippets and the exact
standard clause or official doc URL for each rule. Target ISO C23; mark C2y (next standard, draft) items clearly as "draft / not yet standard".
Same build/test rules as the other C parts: Makefile with all/test/clean/asan, `-std=c23 -Wall -Wextra -Wpedantic -g`, `make test`, tiny CHECK macro tests.

Modules (all NEW; each has a project with TODO(n) tasks and tests):
01-undefined-behavior: UB vs implementation-defined vs unspecified; signed overflow, shifts, strict aliasing/effective type, uninitialized reads,
   unsequenced side effects, pointer provenance, null deref, out-of-bounds; how optimizers exploit UB (with a compiled example); -fwrapv,
   -fno-strict-aliasing, -fsanitize=undefined; erroneous behaviour discussion in C2y. Project: find and fix 8 planted UB bugs; tests run under UBSan.
02-integers-and-types: integer promotions, usual arithmetic conversions, signed/unsigned pitfalls, size_t/ptrdiff_t/intptr_t, fixed-width & least/fast,
   _BitInt(N), <stdckdint.h>, <stdbit.h>, floating point (IEEE 754, FLT_EVAL_METHOD, decimal floats _Decimal32/64/128 optional), bool. Project: checked math lib.
03-api-design-ownership: header design, opaque types, const-correctness, ownership/lifetime conventions (who frees), error handling patterns
   (return codes, errno, out-params, error structs), goto-cleanup, __attribute__((cleanup)), C2y `defer` TS status, [[nodiscard]], restrict,
   versioning and ABI stability. Project: design a small key-value store API with an opaque handle; tests + ASan.
04-generic-programming: _Generic, typeof, macro hygiene (do{}while(0), argument evaluation once, __VA_OPT__), X-macros, void* containers,
   intrusive containers (container_of), type-safe generic vector via macros. Project: generic typed vector + hash map.
05-concurrency: <threads.h> and pthreads, <stdatomic.h>, memory orders, data races (definition from the standard), mutex/condvar, thread_local,
   call_once, lock-free SPSC queue; ThreadSanitizer. Project: SPSC ring buffer + thread-pool counter; tests under -fsanitize=thread.
06-strings-and-unicode: null-terminated strings and their costs, length-carrying string views, UTF-8, char8_t/char16_t/char32_t, u8"" literals (C23 type change),
   <uchar.h> mbrtoc8/c8rtomb, Annex K (bounds-checking interfaces) status and why it is rarely used, strdup/strndup (C23), memccpy (C23). Project: string-view + UTF-8 validator.
07-build-and-tooling: Make vs CMake (current CMake 4.x; read cmake.org), compile_commands.json, pkg-config, static/shared libs, symbol visibility,
   clang-format, clang-tidy, GCC -fanalyzer, cppcheck, include-what-you-use, warnings policy (-Werror in CI only), a CI example (GitHub Actions YAML as text).
   Project: convert a Makefile project to CMake with tests via ctest (test command still `make test` wrapping cmake+ctest; NOT RUN if cmake missing).
08-testing-and-quality: unit testing (own harness vs Unity/cmocka/Criterion), test doubles via link seams and function pointers, coverage (gcov/lcov, llvm-cov),
   fuzzing (libFuzzer/AFL++), property-based ideas, sanitizers in CI. Project: add tests + a link-seam mock to a module with I/O.
09-secure-coding: SEI CERT C rules overview (top rules with examples), MISRA C:2025 overview (what it is, no rule text copying), memory-safety strategy for C codebases,
   hardening flags (cross-reference allowed only as text, no module references), clang -fbounds-safety (status), safe allocation patterns, secrets handling (memset_explicit).
   Project: audit and fix a small vulnerable parser; tests include attack inputs.
10-performance: measure first (perf, gprof, valgrind --tool=callgrind/cachegrind), cache locality (AoS vs SoA), branch prediction, restrict, inline, LTO, PGO,
   vectorization reports, benchmarking pitfalls. Project: optimize a slow matrix/histogram routine; tests check correctness; a bench target prints timings.
11-portability-and-standards: __STDC_VERSION__ values per standard, feature-test macros, optional features (VLA, atomics, threads, complex), POSIX vs Windows (MSVC C11/C17 support),
   endianness, alignment (alignas/alignof, aligned_alloc), C2y preview (draft items such as _Countof, if-declarations, defer TS — confirm each on open-std.org WG14 pages).
   Project: a portable little library with compile-time feature detection.
Check facts on: https://www.open-std.org/jtc1/sc22/wg14/ (N3220 = C23 working draft, C2y papers), https://gcc.gnu.org/projects/c-status.html,
https://clang.llvm.org/c_status.html, https://en.cppreference.com/w/c, https://wiki.sei.cmu.edu/confluence/display/c . Cite each.
Report file: reports/clang-C.md
