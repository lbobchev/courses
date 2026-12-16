# Performance in C: Measure, Cache, Branches, and the Optimizer

> **Level:** Advanced · **Time:** 5-7 hours · **Tested with:** ISO C23; gcc 14.2 and clang 19.1.7 on Linux x86-64; valgrind 3.x; gprof (GNU binutils); Linux `perf` (not run here)

## What you will build

You get a small library with five slow or incomplete routines.
They are a timer, a matrix multiply, a byte histogram, a counting loop, and a particle update.
You write the fast version of each one. Tests check that every fast version gives the same result as the slow reference. A `bench` program prints the time of each pair, so you see the effect of your change.

## What you will learn

- Measure a program with a timer, a profiler, and a cache simulator before you change it.
- Explain how the CPU cache and the access pattern decide the speed of a loop.
- Change the data layout (array of structures to structure of arrays) and the loop order to fix cache use.
- Use `restrict`, `inline`, and simple loops so that the compiler can vectorize.
- Read a vectorization report and decide what to change.
- Choose and use link-time optimization (LTO) and profile-guided optimization (PGO).
- Write a benchmark that does not lie.

## Before you start

### Prerequisites (skills)

- You can write C with arrays, pointers, structs, `malloc`, and `free`.
- You can compile with `gcc` or `clang` and read a `Makefile` with the targets `test`, `bench`, and `clean`.
- You know that `-O0`, `-O1`, `-O2`, and `-O3` are optimization levels.
- You know what a CPU cache is, at a basic level.

### Setup

1. Get the tools: `gcc` 14 or `clang` 19, `make`, `valgrind`, and `gprof`. Linux `perf` is optional.
2. Open a shell in one of the two folders and run these commands:

```sh
cd solution          # or: cd project
make test            # builds with AddressSanitizer and UBSan, runs 5 tests
make bench           # builds with -O2 and prints one timing per routine
make report          # prints which loops the compiler vectorized
make clean
```

3. To use another compiler, run `make test CC=clang`.
4. In `project/`, `make test` fails until you finish the tasks. `make bench` runs, but the numbers of the unfinished routines mean nothing.

## 1. Measure first

Most code is not the slow part. A program spends most of its time in a few loops. If you change code that you did not measure, you often waste time and make the code harder to read.

The loop for all work in this module:
1. Write a test that proves the result is correct.
2. Measure. Find the hot spot (the code where the time goes).
3. Change one thing.
4. Run the test. Measure again.
5. Keep the change only if the number improves and the test passes.

Algorithm first. An O(n log n) algorithm on a slow loop beats an O(n^2) algorithm on a tuned loop for large n. Tune a loop only after the algorithm and the data structure are right.

Always measure a build with the same flags as the release build, normally `-O2`. A timing at `-O0` tells you nothing about the optimized program.

## 2. Tools: timers, profilers, simulators

A timer measures one piece of code. A profiler tells you where the time goes. Use the right tool for the question.

| Question | Tool |
| --- | --- |
| How long does this function take? | `clock_gettime` in your own benchmark |
| Which functions use the time? | `perf record` and `perf report`, or `gprof` |
| Which lines cause cache misses? | `valgrind --tool=cachegrind` |
| Which call path costs most? | `valgrind --tool=callgrind` |
| How many cycles, instructions, branch misses? | `perf stat` |

`perf` (Linux only) reads the hardware counters of the CPU. It needs the package `linux-perf` or `linux-tools` and often a permission setting.

```sh
perf stat -e cycles,instructions,cache-misses,branch-misses ./build/bench
perf record -g ./build/bench
perf report
```

`gprof` needs a build with `-pg`. It samples the program and counts calls.

```sh
gcc -std=c23 -O2 -pg -Isrc src/bench.c src/perf.c -o build/bench_pg
./build/bench_pg          # writes gmon.out
gprof -b -p ./build/bench_pg gmon.out
```

`valgrind` runs the program on a simulated CPU. It is slow (20 to 100 times) but exact and repeatable. It does not need special permissions.

```sh
valgrind --tool=cachegrind ./build/bench
valgrind --tool=callgrind ./build/bench
callgrind_annotate callgrind.out.<pid>
```

Compile with `-g` so that the tools show source lines. `perf record -g` needs frame pointers (`-fno-omit-frame-pointer`) or the option `--call-graph dwarf` to build call stacks.

## 3. Write a benchmark that does not lie

A benchmark is a program. It can be wrong. These are the common faults:

- **Dead code removal.** If the compiler sees that nobody uses the result, it removes the work. Store the result in a `volatile` variable, or print a checksum at the end. The `bench.c` of this module does both.
- **Constant folding.** If the input is a constant, the compiler can compute the answer at compile time. Fill inputs at run time, from a pseudo-random generator with a fixed seed.
- **Cold start.** The first run loads the cache, maps the memory pages, and fills the branch predictor. Run the work more than once and use the best time, or the median.
- **One sample.** One measurement has noise. Take at least 5 and report the minimum or the median. The minimum is the least noisy estimate of the cost of the code itself.
- **Wrong clock.** `clock()` measures CPU time of all threads. `time(NULL)` has a resolution of one second. Use `clock_gettime(CLOCK_MONOTONIC, ...)`. The wall clock (`CLOCK_REALTIME`) can jump.
- **Frequency scaling and other load.** The CPU changes its clock speed. Other programs use the cache. Close other programs and run the test many times.
- **Different inputs.** Compare the slow and fast version on the same data.
- **Unrealistic data.** A branch benchmark with sorted data hides the cost of mispredictions. Use data that looks like production data.

A timer function for this module:

```c
#define _POSIX_C_SOURCE 200809L
#include <stdint.h>
#include <time.h>

uint64_t timer_now_ns(void)
{
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return (uint64_t)ts.tv_sec * 1000000000u + (uint64_t)ts.tv_nsec;
}
```

`clock_gettime` is POSIX, not ISO C. With `-std=c23` you must define `_POSIX_C_SOURCE` before the first `#include`. ISO C has `timespec_get` (C11).
It only supports `TIME_UTC`, which is not monotonic.

## 4. The cache and the access pattern

The CPU is much faster than main memory. A cache keeps recent data close to the CPU. It moves memory in blocks called cache lines. A cache line is normally 64 bytes.

- Reading `a[i]` loads the whole line of 64 bytes. The next 15 `int` values are now free.
- A loop that goes through memory in order (stride 1) uses every byte of each line. The hardware prefetcher also sees the pattern and loads lines early.
- A loop that jumps (stride N) uses 8 bytes of every 64-byte line. It can be 5 to 20 times slower, with the same number of operations.

C stores a two-dimensional array in row-major order: `a[i][j]` and `a[i][j+1]` are neighbors. For an N by N matrix stored in one array, the element `(i, j)` is `a[i * n + j]`.

```c
for (size_t i = 0; i < n; i++)
    for (size_t j = 0; j < n; j++)
        sum += a[i * n + j];      /* stride 1: fast */

for (size_t j = 0; j < n; j++)
    for (size_t i = 0; i < n; i++)
        sum += a[i * n + j];      /* stride n: slow for large n */
```

Rule: the innermost loop should change the last index.

The size of the working set matters. If the data fits in the L1 cache (about 32 KiB), loops are very fast. If it fits in L2 or L3, they are fast. If it does not, memory speed limits the loop. Check the sizes with `lscpu` or `getconf -a | grep CACHE`.

## 5. Task: matrix multiply and the loop order

The textbook multiply of two N by N matrices has three loops: `i`, `j`, `k`.

```c
for (size_t i = 0; i < n; i++)
    for (size_t j = 0; j < n; j++) {
        double sum = 0.0;
        for (size_t k = 0; k < n; k++)
            sum += a[i * n + k] * b[k * n + j];
        c[i * n + j] = sum;
    }
```

In the inner loop, `a` moves with stride 1 but `b[k * n + j]` moves with stride `n`. Each step loads a new cache line of `b`.

Change the order to `i`, `k`, `j`. Now the inner loop reads `b[k * n + j]` and updates `c[i * n + j]`, both with stride 1. The value `a[i * n + k]` is constant in the inner loop, so the compiler keeps it in a register.

```c
for (size_t i = 0; i < n; i++)
    for (size_t k = 0; k < n; k++) {
        const double aik = a[i * n + k];
        for (size_t j = 0; j < n; j++)
            c[i * n + j] += aik * b[k * n + j];
    }
```

Clear `c` before the loops, because this version adds to it. Both versions add the products for one element in the same order (`k` from 0 up), so the floating-point result is equal. A different order of additions can change a floating-point result. The tests use small whole numbers, where every sum is exact in `double`, so any order gives the same value.

For large matrices, blocking (tiling) the loops gives more speed. A production program uses a tuned library (BLAS) and not its own loops.

## 6. Task: structure of arrays and array of structures

You often store many objects of one type. There are two layouts.

```c
typedef struct { float x, y, vx, vy; } particle_aos;   /* array of structures (AoS) */
particle_aos *p;  /* p[i].x, p[i].y, p[i].vx, p[i].vy are neighbors */

typedef struct { float *x, *y, *vx, *vy; size_t n; } particles_soa;   /* structure of arrays (SoA) */
```

Use AoS when you use all fields of one object together. Use SoA when a loop uses only some fields of many objects. In the loop `x += vx * dt`, the AoS layout loads `y` and `vy` into the cache and never uses them. The SoA layout loads only the bytes that it needs. SoA also gives the compiler simple loops.
The compiler can turn these loops into vector instructions (see section 9).

The `soa_alloc` function of this module makes one block of memory and gives each array a quarter of it. One `free` releases it.

Hot/cold splitting is the same idea: move the rarely used fields of a big struct to a second struct and keep the hot fields small.

Measure before you choose. For a small number of objects, or for random access to one object at a time, AoS is simpler and as fast. The result in your `bench` output can be small.
The compiler also vectorizes AoS loops, but less well.

## 7. Task: branches and the predictor

A CPU works on many instructions at the same time (a pipeline). At a branch (`if`), it guesses the way (branch prediction) and goes on. A wrong guess (a misprediction) throws away the work of 10 to 20 cycles.

- A branch that is nearly always the same way is cheap.
- A branch that is random, like `v[i] < 500` on random data, mispredicts about half of the time.

Two ways to fix it:
1. Sort the data first. The branch becomes predictable. This pays only if you sort once and use the data many times.
2. Remove the branch (branch-free code). A comparison gives 0 or 1 in C, so you can add it.

```c
size_t count_below_branchless(const int32_t *v, size_t n, int32_t limit)
{
    size_t count = 0;
    for (size_t i = 0; i < n; i++)
        count += (size_t)(v[i] < limit);
    return count;
}
```

The compiler often makes this change by itself (a conditional move or a vector compare). In the sample run with gcc 14 at `-O2`, the two versions have the same time. That is a result, and it is the point: measure, because the compiler may already do your work. Do not write branch-free code with tricks that hide the meaning of the code.
Write such code only when a measurement shows a gain.

Other help for branches: C23 has no standard hint like C++ `[[likely]]`. GCC and clang have `__builtin_expect(cond, 1)`. Use it only for a branch that you measured, such as an error path. Put the rare path in a separate function, and mark it `[[gnu::cold]]` or `__attribute__((cold))`.

## 8. Task: histogram and dependencies between iterations

A histogram counts how often each value appears.

```c
for (size_t i = 0; i < n; i++)
    counts[data[i]]++;
```

If many equal bytes follow each other, each `counts[x]++` must wait for the store of the previous one (a store-to-load dependency). The CPU cannot run the increments in parallel.

Use several tables. Count byte `i` in table 0, byte `i + 1` in table 1, and so on. The increments go to different memory, so they run at the same time. At the end, add the tables.

```c
uint32_t sub[4][256] = {};
size_t i = 0;
for (; i + 4 <= n; i += 4) {
    sub[0][data[i]]++;
    sub[1][data[i + 1]]++;
    sub[2][data[i + 2]]++;
    sub[3][data[i + 3]]++;
}
for (; i < n; i++)
    sub[0][data[i]]++;
```

Do not forget the tail: the last `n % 4` bytes. A test with `n = 0, 1, 3, 4, 5` finds this mistake.

The gain depends on the data. For random data the gain is small. For data with long runs of one value (for example a mostly black image), the gain is large. Try both.

## 9. restrict, aliasing, and vectorization

Two pointers alias when they can point to the same memory. The compiler must assume that a write through one pointer can change what the other one reads.

```c
void add(float *a, const float *b, size_t n)
{
    for (size_t i = 0; i < n; i++)
        a[i] += b[i];       /* the compiler asks: can a[i] change b[i + 1]? */
}
```

`restrict` is a promise from you to the compiler.
During the lifetime of this pointer, only this pointer (or a value computed from it) reads or writes the object. The compiler can then reorder, keep values in registers, and use vector instructions.

```c
void add(float *restrict a, const float *restrict b, size_t n);
```

The promise is yours. If the objects overlap and you wrote `restrict`, the behavior is undefined, and there is no warning. `memcpy` uses `restrict` for this reason, and `memmove` does not.

Vectorization (SIMD) means that one instruction works on 4, 8, or more values. On x86-64, plain `-O2` gives 16-byte SSE2 vectors. GCC enables the loop vectorizer at `-O2` since version 12, with a cheaper cost model. `-O3` is more aggressive. `-march=native` allows newer instructions (AVX2, AVX-512) but the binary then fails on older CPUs. Do not ship `-march=native` for general users. Use a fixed target such as `-march=x86-64-v3`, or choose the code at run time.

Make the loop easy to vectorize:
- A simple counted `for` loop with a known end.
- No `break` or early `return` in the body.
- No calls to functions that the compiler cannot see.
- No dependency between iterations (`a[i]` does not need `a[i - 1]`).
- Unit stride, no indirect index like `a[idx[i]]`.

Ask the compiler what it did:

```sh
gcc -O3 -fopt-info-vec-optimized -fopt-info-vec-missed -c src/perf.c
clang -O3 -Rpass=loop-vectorize -Rpass-missed=loop-vectorize -c src/perf.c
```

`make report` runs the right command for your compiler. A line like `loop vectorized using 16 byte vectors` is a success. A line like `possible alias` or `couldn't vectorize loop` tells you the reason.
Even with `restrict`, GCC sometimes adds a run-time overlap check. The message is "loop versioned for vectorization because of possible aliasing". That is correct code, not a bug.

Floating-point sums do not vectorize at `-O2`, because adding in a different order can change the result. `-ffast-math` allows it, but it also removes NaN and infinity handling. Use it only when you know that your code does not depend on them.

## 10. inline, function calls, and LTO

A call has a cost: the arguments, the jump, and the return. The larger cost is lost optimization: the compiler cannot move code across the call.

Inlining puts the body of the function at the call site. The compiler decides. In C, `inline` is a hint. Use `static inline` for small functions in headers.

```c
static inline uint32_t rotl32(uint32_t x, unsigned k)
{
    return (x << k) | (x >> (32u - k));
}
```

The compiler can only inline a function whose body it sees in the same translation unit (the `.c` file after the preprocessor). A function in another `.c` file is a closed box.

Link-time optimization (LTO) fixes this. The compiler stores its internal form in the object files. At link time, it sees all of the program.

```sh
gcc -O2 -flto -c a.c
gcc -O2 -flto -c b.c
gcc -O2 -flto a.o b.o -o prog     # pass -flto and -O2 to the link command too
```

Pass the same optimization flags to the link step. LTO makes the build slower and uses more memory. It often gives a few percent, and more when small functions are in other files. Use `gcc-ar` and `gcc-ranlib` (or `llvm-ar`) for static libraries that hold LTO objects.

Avoid `inline` on big functions: the code grows, and the instruction cache can then be the new limit.

## 11. Profile-guided optimization (PGO)

PGO uses a real run to tell the compiler which branches are hot, which functions are called often, and which code is cold. It helps inlining, code layout, and branch hints.

```sh
gcc -O2 -fprofile-generate -o prog_gen src/bench.c src/perf.c -Isrc
./prog_gen                                     # writes .gcda files
gcc -O2 -fprofile-use -fprofile-correction -o prog src/bench.c src/perf.c -Isrc
```

With clang the steps use `-fprofile-instr-generate` and `-fprofile-instr-use=file.profdata`, and the tool `llvm-profdata merge`.

```sh
clang -O2 -fprofile-instr-generate -o prog_gen src/bench.c src/perf.c -Isrc
LLVM_PROFILE_FILE=prog.profraw ./prog_gen
llvm-profdata merge -output=prog.profdata prog.profraw
clang -O2 -fprofile-instr-use=prog.profdata -o prog src/bench.c src/perf.c -Isrc
```

The run must look like real use. A profile of a wrong workload makes the program slower. Build the profile again after a big code change. PGO is the last step, after the algorithm, the layout, and the flags are right. (The PGO commands above are not run in this module: "not confirmed" for exact flag spelling on other compiler versions.)

## 12. Other costs to know

- **Memory allocation.** `malloc` and `free` in a hot loop are slow. Allocate once, outside the loop. An arena (one big block that you hand out in pieces and free all at once) is a common fix.
- **Alignment.** A vector load across a cache line costs more. `alignas(64)` on hot arrays, or `aligned_alloc`, avoids it.
- **False sharing.** Two threads write to two variables in the same cache line. The line moves between the cores all the time. Pad hot per-thread data to 64 bytes.
- **Integer division and modulo.** They are slow (20 to 40 cycles). Use a power of two and a mask (`x & (n - 1)`) in a hot loop.
- **`size_t` loop counters.** Use `size_t` or `ptrdiff_t` for indexes. A signed `int` index can make the compiler widen it on each use. An unsigned type never overflows in an undefined way, so the compiler can assume less.
- **Strings.** `strlen` in the loop condition (`i < strlen(s)`) makes a loop O(n^2). Compute it once.
- **I/O.** One `printf` per line is slow for 1 million lines. Use a buffer, or `fwrite` of a block.

## 13. A short checklist

1. Is the algorithm right? Fix this first.
2. Is the program built with `-O2`? Is it the same build that you measure?
3. Does a profiler show the hot spot?
4. Is the access pattern stride 1? Is the data layout right for the loop?
5. Did the compiler vectorize the loop? If not, read the report.
6. Is a branch random? Is the data sorted? Can the branch go?
7. Are small functions in other files? Try `-flto`.
8. Last: PGO and `-march`.
9. After every change: the test must pass and the number must improve.

## Coming from another language

In Java, Python, or JavaScript the runtime has a JIT compiler and a garbage collector. They hide layout and aliasing. In C you control both: the compiler does exactly what you write and uses `restrict` only when you promise it. Profilers like `perf` work the same way as in other languages, but they show machine instructions and cache misses.

## Project tasks

The starter files are `project/src/perf.c` and the tests in `project/tests/test_main.c`. Change only `perf.c`.

1. **Timer** (`timer_now_ns`). Goal: return the monotonic time in nanoseconds. Hint: `clock_gettime(CLOCK_MONOTONIC, &ts)`; add `ts.tv_sec * 1000000000` and `ts.tv_nsec`. Test: `test_timer` sleeps 3 ms and checks that the clock advanced by at least 2 ms and less than 2 s.
2. **Matrix multiply** (`matmul_fast`). Goal: same result as `matmul_naive` with the loop order `i`, `k`, `j`. Hint: clear `c` first. Keep `a[i * n + k]` in a local variable. Test: `test_matmul_fast` compares exactly for sizes 1, 2, 17, 64, a matrix times the identity, and size 0.
3. **Histogram** (`histogram_fast`). Goal: four tables, same counts as `histogram_naive`. Hint: handle the tail; write all 256 entries of `counts`, because the test fills the array with garbage first. Test: `test_histogram_fast` for sizes 0, 1, 3, 4, 5, 1003, 100000, and checks that the total equals `n`.
4. **Branch-free count** (`count_below_branchless`). Goal: count values less than `limit` with no `if`. Hint: add the comparison result. Test: `test_count_below` uses `INT32_MIN`, `INT32_MAX`, negative limits, and `n = 0`.
5. **Structure of arrays** (`step_soa`). Goal: `x += vx * dt` and `y += vy * dt` on the separate arrays. Hint: local `restrict` pointers; two simple loops. Test: `test_step_soa` runs 3 steps on both layouts and compares every field with `==`.
The Makefile uses `-ffp-contract=off` so that both layouts do the same arithmetic.

After the tasks, run `make bench`, then `make report`, and read the output. Try `valgrind --tool=cachegrind ./build/bench`.

## Run the tests

```sh
cd solution
make test
```

Expected result: `5 passed, 0 failed`. In `project/` the starter gives `0 passed, 5 failed` until you finish the tasks.

## Common mistakes

- Timing code whose result is not used. The compiler removes it and you measure 0 ms.
- Using `restrict` on pointers that overlap. The result is undefined and often wrong only at `-O3`.
- Comparing floating-point results with `==` after you change the order of the additions.
- Forgetting to clear the output array in `matmul_fast`, or the tail in `histogram_fast`.
- Benchmarking with `-O0`, with the address sanitizer on, or on a loaded machine. The `make test` build uses sanitizers and is for correctness only. `make bench` uses `-O2` and no sanitizer.
- Using `-march=native` in a binary that you give to other people.
- Reading one timing as the truth. Run it again and look at the spread.

## Going further

1. Add a blocked (tiled) matrix multiply with a block size of 32 and compare it for n = 1024.
2. Run `valgrind --tool=cachegrind` on `matmul_naive` and `matmul_fast` and compare the data cache miss counts. Use `cg_annotate` on the output file.
3. Build the bench with `-flto`, then with PGO, and compare. Record the flags with each number.
4. Put the `step_aos` loop in a second file and measure the effect of `-flto` on a function call from `bench.c`.

## Verification status

Run in `solution/` on Linux x86-64 with gcc 14.2 and clang 19.1.7:
- `make test`: `5 passed, 0 failed`, no compiler warnings.
- `make test CC=clang`: `5 passed, 0 failed`.
- `make bench`: runs. Sample result (gcc 14.2, `-O2`): `matmul_naive 384` 104.8 ms, `matmul_fast 384` 55.6 ms, `histogram_naive` 13.6 ms, `histogram_fast` 11.4 ms, `count_below` branchy and branchless both about 3 ms, `step_aos` 1.9 ms, `step_soa` 2.0 ms. Numbers vary by machine.
- `make report` (gcc): lists loops "vectorized using 16 byte vectors".
- `gprof -b -p` on a `-pg` build of the bench: `matmul_naive` was the largest entry (about 50 percent).
- `valgrind --tool=cachegrind --cache-sim=no ./build/bench`: runs to the end.
- In `project/`: `make test` gives `0 passed, 5 failed`; the code compiles without warnings.

NOT RUN: `perf stat`, `perf record` (the `perf` tool is not installed here). NOT RUN: `-flto` and PGO builds (the commands in sections 10 and 11 come from the compiler manuals and are not confirmed on this machine). NOT RUN: Windows or macOS builds; `clock_gettime` is POSIX. The speed gain of AoS against SoA was small in the sample run, and the branch-free count gave no gain at `-O2`; both are honest results, not errors.

## Sources

Sources listed, not re-read for this module. Facts from my own knowledge are marked "not confirmed" where I am unsure.
- GCC optimization options (`-O2`, `-O3`, `-flto`, `-fprofile-generate`, `-fprofile-use`, `-fopt-info`, `-ffp-contract`, `-march`): https://gcc.gnu.org/onlinedocs/gcc/Optimize-Options.html. Cited for: the flags in sections 9 to 11.
- GCC auto-vectorization status and reports: https://gcc.gnu.org/projects/tree-ssa/vectorization.html. Cited for: the vectorization reports in section 9.
- Clang remarks and `-Rpass`: https://clang.llvm.org/docs/UsersManual.html. Cited for: the `-Rpass` flags in section 9.
- Clang profile-guided optimization: https://clang.llvm.org/docs/UsersManual.html#profile-guided-optimization. Cited for: the clang PGO steps in section 11.
- `restrict` and `inline` in C (ISO C23 draft N3220, 6.7.4 and 6.7.4.1): https://www.open-std.org/jtc1/sc22/wg14/www/docs/n3220.pdf. Cited for: the meaning of `restrict` and `inline` in section 9 and section 10.
- `restrict`: https://en.cppreference.com/w/c/language/restrict. Cited for: the meaning of `restrict`.
- `timespec_get`: https://en.cppreference.com/w/c/chrono/timespec_get. Cited for: the `timespec_get` and `TIME_UTC` facts in section 3.
- `clock_gettime`: https://man7.org/linux/man-pages/man3/clock_gettime.3.html. Cited for: `CLOCK_MONOTONIC` and `CLOCK_REALTIME` in section 3.
- `perf`: https://man7.org/linux/man-pages/man1/perf.1.html and https://perfwiki.github.io/main/. Cited for: the `perf` commands in section 2.
- gprof: https://sourceware.org/binutils/docs/gprof/. Cited for: the `gprof` commands in section 2.
- Valgrind Cachegrind and Callgrind: https://valgrind.org/docs/manual/cg-manual.html and https://valgrind.org/docs/manual/cl-manual.html. Cited for: the `valgrind` commands in section 2.
- Ulrich Drepper, "What Every Programmer Should Know About Memory", 2007 (cache lines, access patterns): https://people.freebsd.org/~lstewart/articles/cpumemory.pdf. Cited for: the cache line and access pattern facts in section 4.
- GCC `-O2` vectorization since GCC 12 (very-cheap cost model): https://gcc.gnu.org/gcc-12/changes.html (not confirmed in detail). Cited for: the GCC 12 change in section 9.
- The sample timings and the `-ffp-contract=off` choice are from my own runs and design in this module.

Content without a source is the author's own design.
