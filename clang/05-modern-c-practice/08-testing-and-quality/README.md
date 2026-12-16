# Testing and Quality for C Code: Unit Tests, Seams, Coverage, and Fuzzing

> **Level:** Intermediate · **Time:** 5-6 hours · **Tested with:** ISO C23; gcc 14.2 (gcov); clang 19.1.7 (libFuzzer, llvm-cov 19); AddressSanitizer and UBSan

## What you will build

You work on a small sensor monitor. The monitor does these tasks:

- It reads samples through a hardware layer (`hal_read_sample`).
- It retries failed reads.
- It computes statistics.
- It writes a report through a callback.

You write these parts:

- a mock of the hardware layer, which replaces the real layer at link time,
- a strict text parser,
- the monitor logic,
- the report writer.

The tests use scripted data and failure injection. They also use a property-style test with a fixed random seed. The project has targets for coverage and for fuzzing.

## What you will learn

- Write unit tests with a small own harness, and compare it with the common C test frameworks.
- Isolate code from I/O with a link seam, and with a function-pointer seam.
- Build test doubles: a stub, a mock that records calls, and a capture sink.
- Measure line and branch coverage with `gcov` and `llvm-cov`, and explain what coverage does not show.
- Write a libFuzzer target and a deterministic fuzz smoke test.
- Run sanitizers in every test run and in CI.

## Before you start

Prerequisites (skills):

- You can write a C function with pointer and `size_t` parameters.
- You can use function pointers.
- You can compile and link a program from several `.c` files.
- You can read a `Makefile` with the targets `all`, `test`, `asan`, and `clean`.

Setup:

1. Install the tools. You need `gcc` 14 or `clang` 19, and `make`. For coverage with LLVM, you need `llvm-cov` and `llvm-profdata`. On Debian, the packages are `llvm-cov-19` and `llvm-profdata-19`. For fuzzing, you need `clang` with the libFuzzer runtime.
2. Run these commands in the `solution` folder or the `project` folder.

```sh
cd solution          # or: cd project
make test            # UBSan build, runs the 10 tests
make asan            # AddressSanitizer + UBSan build, same tests
make coverage        # gcov, checks 90 percent of lines for the library code
make coverage-llvm LLVM_PROFDATA=llvm-profdata-19 LLVM_COV=llvm-cov-19
make fuzz-smoke      # deterministic, works with gcc and clang
make fuzz FUZZ_TIME=10   # libFuzzer, needs clang
make all             # builds build/monitor_app with the real hardware layer
make clean
```

3. To use another compiler, run `make test CC=clang`.

## 1. Why test, and what a unit test is

A unit test runs one small piece of code with a known input, and checks the result. A good test is:

- **Fast**, in milliseconds, so that you can run it after every change.
- **Deterministic**. It gives the same result each time. It uses no clock, no network, and no random seed from the system.
- **Isolated**. It does not depend on other tests or on the machine, such as files or devices.
- **Specific**. When it fails, its name tells you what broke.

C adds two problems. The code often talks to hardware or to the operating system directly. Also, bugs such as memory errors can pass a test by luck. The cure is seams (section 5) and sanitizers (section 9).

## 2. A tiny own test harness

You need very little to start. This is the harness in `tests/check.h`:

```c
#define CHECK(cond)                                                   \
    do {                                                              \
        if (!(cond)) {                                                \
            fprintf(stderr, "  %s:%d: CHECK(%s) failed\n",            \
                    __FILE__, __LINE__, #cond);                       \
            _exit(1);                                                 \
        }                                                             \
    } while (0)

#define RUN(fn) run_test(#fn, fn)
```

`run_test` forks a child process for each test. It reports `PASS` or `FAIL` from the exit status of the child:

- A crash, an abort, or a sanitizer report in one test fails only that test.
- Global state in the code under test starts fresh for every test.
- The cost is that the harness works only on POSIX systems (it uses `fork`). It is also a bit slower.

The main function:

```c
int main(void)
{
    RUN(test_parse_valid);
    RUN(test_monitor_retries);
    return check_summary();       /* non-zero exit code when a test failed */
}
```

Rules for good tests:

1. Use one behavior for each test function. Give the function a name that says which behavior it tests.
2. Test the edges: empty, one, maximum, minimum, and just below and just above a limit.
3. Test the error paths as much as the good paths.
4. Check the result **and** the effects, such as the calls made and the state changed.
5. A test must be able to fail. Make a small change in the code, and check that a test fails. This is a "mutation check".

## 3. Test frameworks for C

| Framework | Style | Notes |
|---|---|---|
| Own harness (this module) | macros | no dependency. You maintain it. |
| Unity (ThrowTheSwitch) | `TEST_ASSERT_*` macros, and a runner generator | small. Popular in embedded work. |
| CMocka | assertions, mock objects, `will_return`, `expect_*`, and function wrapping with the linker `--wrap` option | needs the library. Runs in one process. |
| Criterion | automatic registration of tests, parameterized tests, and process isolation | larger. Needs the library. |
| Check | forks each test | older |
| Google Test (C++) | can test C code from C++ | needs a C++ compiler |

None of these frameworks is installed on the machine used for this module. NOT RUN: Unity, CMocka, and Criterion. The facts in this table are from memory. They were NOT checked against the documentation of the frameworks. The sources are named below.

How to choose: for a small library, use your own 40-line harness, or Unity. If you need many mocks, use CMocka. Use the framework that your team already knows. All of them need the same discipline of seams and fast tests.

## 4. Test doubles

A **test double** replaces a real dependency in a test.

| Kind | What it does |
|---|---|
| Dummy | fills a parameter, and is never used |
| Stub | returns fixed answers |
| Fake | a working but simple version, such as an in-memory file system |
| Mock | records the calls, so that the test can check them (count and arguments) |
| Spy | a real object that also records calls |

The `hal_mock.c` file of this module is a **scripted stub that is also a mock**. It returns the results that the test pushes into it. It can inject failures. It records the number of calls and the last channel.

## 5. Seams: where to cut the dependency

A seam is a place where you can change the behavior without editing the code under test. C has three useful seams.

**a) The link seam.** The code calls `hal_read_sample`, which is declared in `hal.h`. The product program links `hal_real.c`. The test links `mock/hal_mock.c` instead. The code under test is the same object file in both builds.

```c
/* src/hal.h */
int hal_read_sample(int channel, int *out);

/* src/hal_real.c : production, reads a file */
/* mock/hal_mock.c : tests, returns scripted values */
```

```sh
cc ... tests/test_main.c src/parse.c src/monitor.c mock/hal_mock.c      # test build
cc ... src/main.c src/hal_real.c src/parse.c src/monitor.c               # product build
```

Benefits: no change to the production code, no function pointers on hot paths, and no run-time cost. Costs: one mock for each set of link inputs. The mock is global state, so each test must call `hal_mock_reset()`.

Rules:

- Keep the interface small. Here, it has one function.
- Put the mock in its own directory, so that it never ships.
- The state of the mock is `static` inside the mock file. The tests use a small API: `reset`, `push`, `calls`, and `last_channel`.
- Link-time wrapping is another form. The GNU linker option `ld --wrap=symbol` redirects calls of `symbol` to `__wrap_symbol`. CMocka uses this option. It works only with the GNU linker. NOT run in this module.
- A weak symbol (`__attribute__((weak))`) in production code lets a test define the strong version. It works, but it hides the dependency. Use it with care.

**b) The function-pointer seam.** Pass the dependency as a parameter. In this module:

```c
typedef int (*sink_fn)(void *ctx, const char *line);
int monitor_format_report(const monitor_report *rep, sink_fn sink, void *ctx);
```

The production code passes a function that prints. The test passes a function that stores the lines in an array, and that can fail on demand:

```c
typedef struct {
    char lines[8][64];
    int count;
    int fail_at;
} capture;

static int capture_sink(void *ctx, const char *line)
{
    capture *c = ctx;
    if (c->count == c->fail_at) {
        return 7;
    }
    snprintf(c->lines[c->count++], sizeof c->lines[0], "%s", line);
    return 0;
}
```

The `void *ctx` parameter carries the state of the test. Without it, the test would need global variables. This is the standard "callback with user data" pattern.

**c) The preprocessor seam.** `#ifdef TESTING` in the code under test can swap a call for a stub. Avoid this seam. The tests then run code that differs from the production code. Use it only for very old code that has no other option.

**Design for testability:**

1. Separate **decisions** from **effects**. `monitor_run` decides and counts. The hardware layer reads. `parse_sample_line` is pure: text goes in, numbers come out.
2. Pass dependencies in, as callbacks or as a struct of function pointers. Or hide them behind a header with swappable implementations.
3. Avoid hidden global state, `time()`, and `rand()` in the logic. Inject a clock function when you need time.
4. Keep functions small. Each function makes one decision.

## 6. Test the error paths: failure injection

The monitor must keep working when a read fails. The mock script mixes good reads and failed reads:

```c
hal_mock_push(-1, 0);      /* first try fails */
hal_mock_push(-1, 0);      /* retry fails */
hal_mock_push(0, 50);      /* second retry works */
```

With `max_retries = 2`, the first sample needs three calls. The test checks the statistics **and** `hal_mock_calls() == 7`. The number of calls proves that the retry logic reads no more than it needs to.

Typical injected failures are these: `malloc` returns `NULL`, `fopen` fails, `write` returns a short count, or a timeout occurs. For `malloc`, use a link seam, or an allocator in the API. Test each branch that handles an error.

## 7. Parameterized and table-driven tests

Put the cases in an array, and loop over the array:

```c
static const char *const bad[] = {
    "", "ch=", "ch=,val=1", "ch=256,val=1", "ch=1,val=2147483648", "ch=1,val=+5",
};
for (size_t i = 0; i < sizeof bad / sizeof bad[0]; i++) {
    CHECK(parse_sample_line(bad[i], &ch, &v) == -1);
}
```

A failing `CHECK` prints the line of the macro. When you loop, print the index or the input before the check. Then the failure tells you which case failed.

## 8. Property-based ideas

A property is a rule that holds for all inputs. Instead of listing examples, generate many inputs, and check the rule. This module uses two properties:

1. **Round trip**: for every `channel` from 0 to 255, and every `int` value, `parse(format(channel, value))` returns the same numbers.
2. **Normal form**: for any text that the parser accepts, formatting the result and parsing it again gives the same numbers.

```c
static uint64_t rng(void)               /* xorshift64: tiny, fixed seed */
{
    rng_state ^= rng_state << 13;
    rng_state ^= rng_state >> 7;
    rng_state ^= rng_state << 17;
    return rng_state;
}
```

Rules:

- Use a **fixed seed**. A failure must be reproducible. Print the seed or the failing input.
- Include the edge values (`INT_MIN`, `INT_MAX`, 0, and -1) in the generated set.
- Generate text from a small alphabet that is close to the valid format, for example `ch=,val-0123456789`. Pure random bytes rarely get past the first check.
- Properties catch cases that you did not think of. Examples are a number that overflows, or a sign in the wrong place.

There is no standard property-test library for C. Some libraries exist. Examples are "theft" and "RapidCheck" for C++. This module did NOT check them. A small generator and a loop are enough.

## 9. Sanitizers in every test run

Run the same tests under sanitizers. Sanitizers turn silent memory bugs into failures.

| Sanitizer | Flag | Finds |
|---|---|---|
| AddressSanitizer (ASan) | `-fsanitize=address` | out-of-bounds access, use after free, and leaks (LeakSanitizer) |
| UndefinedBehaviorSanitizer (UBSan) | `-fsanitize=undefined` | overflow, bad shifts, null, and misaligned access |
| ThreadSanitizer (TSan) | `-fsanitize=thread` | data races |
| MemorySanitizer (MSan, clang) | `-fsanitize=memory` | uninitialized reads |

Add `-fno-sanitize-recover=all`, so that the first report stops the program with an error code. Compile with `-g -O1`. Debug information gives line numbers, and `-O1` keeps the run fast.

In this module, `make test` uses UBSan. `make asan` uses ASan and UBSan. In CI, run both, and run TSan for threaded code. Do not combine ASan and TSan in one binary.

## 10. Code coverage

Coverage tells which parts of the code the tests ran. It does **not** tell whether the tests check the right results.

Kinds of coverage:

- **Line** coverage: which lines ran.
- **Branch** coverage: which outcomes of each `if` happened (true and false).
- **Function** and **region** coverage: LLVM also reports regions, which are parts of an expression.

**gcov** (GCC):

```sh
cc -std=c23 -O0 -g --coverage tests/test_main.c src/parse.c src/monitor.c mock/hal_mock.c -o test_cov
./test_cov
gcov -n test_cov-parse.gcno test_cov-monitor.gcno
```

- `--coverage` compiles the code with counters, and links the runtime.
- Running the program writes `.gcda` files next to the object files.
- `gcov` reads the `.gcno` and `.gcda` files, and prints `Lines executed:100.00% of 41`. Without `-n`, it writes `.gcov` annotated sources.
- Use `-O0`. Optimization merges and removes lines, and that makes the numbers confusing.
- `gcov -b` adds branch counts. `lcov` and `gcovr` make HTML reports. Neither is installed on the machine used here. NOT RUN: `lcov` and `gcovr`.

The script `tools/check_coverage.sh` reads the output of `gcov -n`. It fails when a library file has less than the given percentage of lines. This script is a **gate** for CI.

**LLVM source-based coverage** (clang):

```sh
clang -O0 -g -fprofile-instr-generate -fcoverage-mapping ... -o test_llvmcov
LLVM_PROFILE_FILE=cov.%p.profraw ./test_llvmcov
llvm-profdata merge -o cov.profdata cov.*.profraw
llvm-cov report ./test_llvmcov -instr-profile=cov.profdata src/parse.c src/monitor.c
```

`%p` puts the process id into the file name. This is important here, because each test runs in a child process, and each child writes its own raw profile.

Result of this module (clang 19, `llvm-cov report`): `parse.c` has 100% of lines and 94.23% of branches. `monitor.c` has 100% of lines and 82.50% of branches. The gcov result is 100% of lines in both files. Observed.

How to use coverage:

1. Look at the **uncovered** code. It shows which cases you forgot.
2. Do not chase 100%. A target of 80 to 90 percent for logic code is common.
3. A line that ran is not a line that was checked. Combine coverage with property tests and with the mutation check of section 2.
4. Do not count the mock and the tests in the percentage.

## 11. Fuzzing

A fuzzer makes inputs automatically. It runs the code with them, and it watches for crashes, sanitizer reports, and timeouts. A **coverage-guided** fuzzer keeps the inputs that reach new code, and it mutates them. It finds bugs that nobody thought to test.

**libFuzzer** (in clang). The target is one function. Source: https://llvm.org/docs/LibFuzzer.html (checked).

```c
int LLVMFuzzerTestOneInput(const uint8_t *data, size_t size)
{
    char *line = malloc(size + 1);
    if (line == nullptr) {
        return 0;
    }
    memcpy(line, data, size);
    line[size] = '\0';
    int channel;
    int value;
    if (parse_sample_line(line, &channel, &value) == 0) {
        char buf[64];
        int n = format_sample_line(buf, sizeof buf, channel, value);
        int ch2;
        int v2;
        if (n < 0 || parse_sample_line(buf, &ch2, &v2) != 0 || ch2 != channel || v2 != value) {
            abort();
        }
    }
    free(line);
    return 0;
}
```

Rules from the libFuzzer documentation (checked): the function takes any input. It must not call `exit()`. It should be fast and deterministic. Keep the target narrow, with one parser for each target. Return 0.

Build and run:

```sh
clang -g -O1 -fsanitize=fuzzer,address,undefined -Isrc fuzz/fuzz_parse.c src/parse.c -o fuzz_parse
./fuzz_parse -max_total_time=10 fuzz/corpus
```

- `fuzz/corpus` holds seed inputs: valid, boundary, and invalid examples. New interesting inputs are saved there.
- `-max_total_time=N` stops after N seconds. `-runs=N` stops after N executions.
- A crash is saved as `crash-<hash>`. To reproduce a crash, run `./fuzz_parse crash-<hash>`. Put the file in your regression tests.
- Copy the input into a C string with a terminator. The `data` pointer is not a C string.
- Use a **property** inside the target. In this module, the property is the round trip. `abort()` reports a violated property as a crash.

Result of `make fuzz FUZZ_TIME=5` on the solution (clang 19.1.7): about 3 million executions in 6 seconds, and no crash. Observed. Result of `make fuzz-smoke`: 100005 inputs, and no crash. Observed.

**A smoke test without libFuzzer.** `fuzz/driver.c` is a `main` function. It calls the same `LLVMFuzzerTestOneInput` with the seed files, and with 100000 inputs from a fixed-seed generator. It works with gcc and clang, and it is deterministic. So it can run on every CI build. It finds only shallow bugs. The real fuzzer runs longer, in a separate job.

**AFL++** is another popular fuzzer. It uses compile-time instrumentation (`afl-clang-fast`) or a binary mode. It reads inputs from files or from standard input, and it has a large set of tools. It is not installed on this machine. NOT RUN. Source: https://aflplus.plus (named. NOT fetched.)

Fuzzing practice:

1. Fuzz every parser, and every function that takes data from outside.
2. Always use sanitizers in a fuzz build.
3. Keep a small corpus in the repository. Add every crash input as a regression test.
4. Run a short fuzz job in CI on each change, and a long one on a schedule.
5. Add a dictionary (`-dict=`) of tokens, such as `ch=` and `,val=`, for text formats.

## 12. What this module's parser teaches

The parser `parse_sample_line` accepts exactly one format:

- the fixed text `ch=`, then 1 or more digits, from 0 to 255,
- the fixed text `,val=`, then an optional `-`, then 1 or more digits in the range of `int`,
- optional white space and a newline at the end, and then the end of the string.

Safe parsing rules:

1. Check each character. Do not assume a format that you did not check.
2. Check for overflow at every digit step (`ckd_mul` and `ckd_add`). Then check the range.
3. Change the outputs only after the whole line is valid. Do not leave half-written results.
4. Reject input, do not guess. Reject `+5`, `0x1`, and spaces inside the number.
5. A parser has a normal form. Formatting the parsed values and parsing them again must give the same values (property 2).

## 13. Structure of a test suite

- Put the tests in `tests/`, the mocks in `mock/`, the fuzz targets in `fuzz/`, and the tools in `tools/`.
- Use one test binary for each library, or one for each area. Keep the build of the tests part of the normal build.
- Name the tests `test_<unit>_<behavior>`.
- Do not test `static` helpers directly. Test them through the public functions. If you must test them, include the `.c` file in the test (a known trick), or move them to an internal header.
- Make failures easy to read. Print the expected value and the actual value.
- Make the suite exit with a non-zero code on failure, so that CI sees the failure.

## 14. Test run in CI

A suitable set of jobs is this:

1. A normal build with `-Werror`, and the tests with UBSan. This job is fast.
2. Tests with ASan and UBSan.
3. Tests with TSan, for threaded code only.
4. A coverage job with a minimum percentage as a gate.
5. A fuzz smoke job on every change. A long fuzz job every night.
6. Static analysis. See the build-and-tooling topics of this course for the commands.

Keep each job to one `make` command, so that a developer can run it locally.

## Coming from another language

- Java, Python: a test runner finds tests by name or by attribute. A mocking library creates mocks at run time, through reflection. C has no reflection. So mocks are written by hand or generated, and they replace code at link time.
- JavaScript: `jest.mock` replaces modules at run time. The link seam is the C version of this idea.
- All: coverage and fuzz tools work with the same ideas. C needs sanitizers more, because memory bugs do not throw exceptions.

## Project tasks

Work in `project/`. Each task has a `TODO(n)` comment. All code compiles. The stubs return placeholders, so the tests fail until you finish.

1. **The link-seam mock**, `mock/hal_mock.c`. Goal: a static script of results and values, a read position, a call counter, and the last channel. `hal_read_sample` returns the scripted results, and it returns `-1` when the script is used up. Hint: keep all state in one `static` struct. `hal_mock_reset` assigns a zeroed struct with `last_channel = -1`. Test: `test_mock_itself` and every monitor test.
2. **The parser and the formatter**, `src/parse.c`. Goal: the strict grammar of section 12. Hint: write a `read_number` helper with `ckd_mul` and `ckd_add`. Check the range last. Test: the valid list, 19 invalid lines, a round trip of 20000 values, and 50000 random texts.
3. **monitor_run**, `src/monitor.c`. Goal: retries, statistics, an alarm, and the three result codes. Hint: the alarm test is `sum > threshold * ok` in `long long`. So there is no division and no overflow. Test: the statistics, the retry count of calls, the errors, the boundary of the alarm, and `INT_MAX` values.
4. **monitor_format_report**. Goal: six lines through the sink. Stop at the first non-zero result. Hint: a small macro that formats one line and returns on error keeps the code short. Test: the exact lines, and a failing sink after two lines.

After the tasks, run the extra targets: `make coverage`, `make fuzz-smoke`, and, with clang, `make fuzz`.

## Run the tests

```sh
cd solution && make test
```

Expected result for `solution/`: `10 passed, 0 failed`. For `project/` at the start: `0 passed, 10 failed`. `make coverage` must print `src/parse.c 100.00%` and `src/monitor.c 100.00%`, and it must exit with 0. `make fuzz-smoke` prints `fuzz smoke: 100005 inputs, no crash`.

## Common mistakes

- The test checks the result, but not the number of calls, so extra retries go unseen.
- The mock keeps its state between tests, because nobody called `reset`.
- The test uses `rand()` or the clock, and it fails once in a while.
- The coverage report shows 100%, and the tests check nothing.
- The fuzz target calls `exit()`, or it keeps state between runs.
- The fuzz target uses the input as a C string without a terminator.
- A property test uses a random seed from the system, and a failure cannot be reproduced.
- The tests build with other flags than the production code, and they miss warnings.

## Going further

- Add tests for two more cases in `monitor_run`. For example, a threshold of 0, and negative samples. Check that the coverage stays above 90%.
- Replace `fopen` in `hal_real.c` with a link-seam mock, and test `hal_read_sample` itself.
- Write a function-pointer seam for a clock (`now_ms`), and test a timeout.
- Add a dictionary file for `make fuzz`. Compare the number of executions needed to reach all branches of the parser.

## Verification status

- `make test` in `solution/` with gcc 14.2.0 (UBSan, `-O1`, `-Wall -Wextra -Wpedantic`): `10 passed, 0 failed`, no warnings. PASSED.
- `make asan` in `solution/` with gcc 14.2.0: `10 passed, 0 failed`. PASSED.
- `make test CC=clang` in `solution/` with clang 19.1.7: `10 passed, 0 failed`. PASSED.
- `make test` in `project/` with gcc 14.2.0: `0 passed, 10 failed`. As expected for the starter.
- `make coverage` (gcov, gcc 14.2.0): `src/parse.c 100.00%`, `src/monitor.c 100.00%`. The gate script exits 0. PASSED.
- `make coverage-llvm` (clang 19.1.7, `llvm-cov-19`): lines 100% for both files. Branches 94.23% and 82.50%. PASSED.
- `make fuzz-smoke` (gcc 14.2.0): `fuzz smoke: 100005 inputs, no crash`. PASSED.
- `make fuzz FUZZ_TIME=5` (clang 19.1.7, libFuzzer): about 3 million runs in 6 seconds, and no crash. PASSED.
- `make all`, and a run of `build/monitor_app 5` with a sensor file of five lines: printed `ok=3`, `failed=2`, `min=10`, `max=140`, `avg=60.00`, `alarm=no`. PASSED.
- A first draft of `tests/test_main.c` missed two `#include` lines. The compiler found them. Fixed.
- NOT RUN: Unity, CMocka, Criterion, AFL++, `lcov`, `gcovr`, MSan, `ld --wrap`, and CI.

## Sources

- https://llvm.org/docs/LibFuzzer.html (checked: `LLVMFuzzerTestOneInput`, build flags, corpus, `-runs`, `-max_total_time`, crash artifacts, and the rules for the target function.)
- https://gcc.gnu.org/onlinedocs/gcc/Gcov.html (checked: only the table of contents of the gcov chapter was returned. The workflow in section 10 was verified by running `gcov`.)
- https://clang.llvm.org/docs/SourceBasedCodeCoverage.html (named for `-fprofile-instr-generate -fcoverage-mapping`. NOT fetched. The commands were run.)
- https://github.com/ThrowTheSwitch/Unity, https://cmocka.org, https://github.com/Snaipe/Criterion, and https://libcheck.github.io/check/ (named. NOT fetched. The table in section 3 is from memory.)
- https://aflplus.plus (named. NOT fetched.)
- https://clang.llvm.org/docs/AddressSanitizer.html and https://gcc.gnu.org/onlinedocs/gcc/Instrumentation-Options.html (the option list was checked in another part of this course. In this module, the flags were run.)
- Content without a source is the author's own design. This includes the sensor monitor design, the tasks, the harness, and the test data.
