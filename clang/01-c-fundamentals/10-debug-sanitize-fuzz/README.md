# Debugging, Sanitizers and Fuzzing in C

> **Level:** Intermediate · **Time:** 6-8 hours · **Tested with:** GCC 14.2.0 (ASan, UBSan, LeakSanitizer), Clang 19.1.7 (libFuzzer), Valgrind 3.x, GDB; ISO C23

## Before you start

- You can write C with pointers, `malloc` and `free`, structs and enums, and compile with a Makefile.
- You can read a function that parses bytes (length checks, `memcpy`).
- You can use a debugger at a basic level: run, break, step, print.
- Recap: a memory error in C is not always a crash. A write past the end of a heap block can change another object and stay silent. The tools in this module make such errors visible.


## What you will build
You get a small parser for a binary key-value format (`kv_parse`) that has three planted faults: a one-byte over-read, a memory leak on error paths, and a wrong key lookup. You fix the helper functions, find each fault with a different tool (unit tests, AddressSanitizer, LeakSanitizer, a libFuzzer harness), and fix it. You also run six tiny exercise programs that each trigger one class of bug, so you learn to read each tool's report. The fuzz run is a manual step of 30 seconds.


## What you will learn
- Use a debugger well: breakpoints with conditions, watchpoints, backtraces, core files.
- Build and read reports of AddressSanitizer, LeakSanitizer and UndefinedBehaviorSanitizer.
- Use Valgrind Memcheck to find uninitialized reads and leaks.
- Write a libFuzzer harness, seed a corpus, run the fuzzer and reproduce a crash.
- Choose the right tool for each class of bug.
- Fix a bug at its root and add a regression test.


### Setup
You need GCC 13 or newer (with `libasan` and `libubsan`), Clang 18 or newer with the fuzzer runtime (`libclang_rt.fuzzer`), Valgrind, GDB and GNU Make.
```bash
sudo apt install build-essential clang gdb valgrind
cd project            # or: cd solution
make                  # builds ./demo
make test             # unit tests, then the exercise checks (they use ASan, UBSan, Valgrind)
make asan             # unit tests with AddressSanitizer + UBSan + LeakSanitizer
make valgrind         # unit tests under Valgrind
make fuzz             # builds build/fuzz_parser (needs clang)
make fuzz-run         # fuzzes for 30 seconds (FUZZ_SECONDS=30)
make clean
```
In `project/` the unit tests fail at first (see Tasks). `make asan` and `make fuzz-run` report the planted faults.



## 1. A method for debugging
1. Reproduce the failure. Make it small and deterministic. Save the input.
2. Observe. Read the error message and the first stack frame in your code. Do not guess.
3. Form one hypothesis. Name what you expect to see if it is true.
4. Test it with one change or one measurement (a print, a watchpoint, an assertion).
5. Fix the cause. Do not hide the symptom.
6. Add a test that fails before the fix and passes after it.
- Compile with `-g`. Use `-O0` or `-Og` while you debug. Optimization removes variables and reorders lines.
- Turn on warnings (`-Wall -Wextra -Wpedantic`) and read them. Many bugs are warnings first.
- The earlier a tool finds the bug, the cheaper the fix: compiler warning, static analysis, unit test, sanitizer, fuzzer, debugger on a crash, production crash.


## 2. GDB in depth
Start: `gdb ./demo`, `gdb --args ./demo file.bin`, or `gdb -p PID` for a running process. In batch mode: `gdb -batch -ex run -ex bt ./demo`.

| Command | Use |
|---------|-----|
| `break file.c:42`, `break func` | stop at a line or function |
| `break func if len > 100` | conditional breakpoint |
| `tbreak func` | stop once, then delete |
| `watch expr` | hardware watchpoint: stop when the value changes |
| `watch -l ptr->field` | watch the memory location, even after `ptr` changes |
| `rwatch expr`, `awatch expr` | stop on read, or on read or write |
| `catch signal SIGSEGV`, `catch syscall write` | stop on a signal or system call |
| `run`, `start` | start the program (`start` stops at `main`) |
| `next`, `step`, `finish`, `until`, `continue` | move |
| `bt`, `bt full`, `frame N`, `up`, `down` | stack |
| `info locals`, `info args`, `info registers` | state |
| `print x`, `print/x x`, `print *p`, `print arr[0]@8`, `print (char)c` | values |
| `x/16xb ptr`, `x/s str`, `x/4gx $sp` | examine memory |
| `display expr` | print at each stop |
| `set var x = 5` | change a variable |
| `call f(3)` | call a function in the program |
| `ptype T`, `whatis x` | types |
| `info breakpoints`, `delete N`, `disable N` | manage |
| `tui enable` or `layout src` | screen with source |
| `record full`, `reverse-next`, `reverse-continue` | go back in time (slow) |
- A watchpoint is the best tool for "who changed this value?". The exercise `exercises/watch_me.c` copies 12 bytes into an 8-byte name field and changes the next field (`balance`). In GDB:
```
(gdb) break main
(gdb) run
(gdb) watch acct.balance
(gdb) continue
Hardware watchpoint 2: acct.balance
Old value = 100
New value = 1852795949
__strncpy_avx2 () at ../sysdeps/x86_64/multiarch/strncpy-avx2.S:507
(gdb) bt
```
  The stop is inside `strncpy`. The backtrace shows which line of your code called it. (Tested with GCC 14.2 on Linux.) The compiler also warns about this call (`-Wstringop-overflow`).
- Hardware watchpoints are fast but limited in number (about 4). Software watchpoints are very slow.
- Core files: `ulimit -c unlimited`, run the program until it crashes, then `gdb ./demo core` (or `coredumpctl gdb`). `bt` shows where it crashed.
- Attach to a hung process: `gdb -p PID`, then `bt` for each thread (`thread apply all bt`).
- `.gdbinit` and `gdb -x script.gdb` run commands from a file. `set print pretty on` makes structs readable.
- GDB cannot see through macros unless you compile with `-g3`. `-O0 -g3` gives the best experience.
- Source: https://sourceware.org/gdb/current/onlinedocs/gdb.html (not fetched)


## 3. Classes of memory bugs and the tool that finds each

| Bug | Example | Best tool |
|-----|---------|-----------|
| Heap buffer overflow or over-read | `a[4]` on 4 ints | AddressSanitizer, Valgrind |
| Stack buffer overflow | `char b[8]; strcpy(b, long)` | AddressSanitizer |
| Global buffer overflow | write past a static array | AddressSanitizer |
| Use after free | `free(p); p[0] = 1;` | AddressSanitizer, Valgrind |
| Use after return or scope | pointer to a local | AddressSanitizer (`detect_stack_use_after_return`) |
| Double free, invalid free | `free(p); free(p);` | AddressSanitizer, glibc message |
| Memory leak | `malloc` with no `free` | LeakSanitizer (part of ASan), Valgrind |
| Uninitialized read | `int x; if (x)` | Valgrind, MemorySanitizer (Clang) |
| Signed overflow, bad shift, null dereference, misaligned access | `INT_MAX + 1` | UndefinedBehaviorSanitizer |
| Data race | two threads write one variable | ThreadSanitizer |
| Logic error | wrong comparison | unit tests, debugger |
| Parsing crash on strange input | length field too large | fuzzer + sanitizer |
- A sanitizer finds bugs only on the paths you run. Combine them with tests and fuzzing that reach many paths.


## 4. AddressSanitizer (ASan)
```bash
gcc -std=c23 -g -O1 -fno-omit-frame-pointer -fsanitize=address -o demo main.c parser.c
```
- ASan adds redzones around heap, stack and global objects and checks each memory access against a "shadow" map. It slows the program by about 2 times and uses more memory (checked in the Clang documentation).
- Use `-O1` or `-O0` with `-g` for good stack traces. Always link with the same `-fsanitize` flags.
- On an error it prints a report and exits (default): `ERROR: AddressSanitizer: heap-buffer-overflow`. Read it from the top:
```
==2840979==ERROR: AddressSanitizer: heap-buffer-overflow on address 0x502000000020 ...
WRITE of size 4 at 0x502000000020 thread T0
    #0 ... in main exercises/heap_overflow.c:11          <- where the bad access happened
0x502000000020 is located 0 bytes after 16-byte region   <- how it relates to the block
allocated by thread T0 here:
    #0 ... in malloc
    #1 ... in main exercises/heap_overflow.c:6           <- where the block was allocated
SUMMARY: AddressSanitizer: heap-buffer-overflow exercises/heap_overflow.c:11 in main
```
  (Output of the project code, shortened.) For use after free there is also a "freed by thread T0 here" section.
- Error kinds: `heap-buffer-overflow`, `stack-buffer-overflow`, `global-buffer-overflow`, `heap-use-after-free`, `stack-use-after-return`, `stack-use-after-scope`, `double-free`, `attempting free on address which was not malloc()-ed`, `alloc-dealloc-mismatch`, `SEGV on unknown address`.
- Options in the environment variable `ASAN_OPTIONS` (colon separated): `detect_leaks=1` (default on Linux), `halt_on_error=0` (continue after an error; needs `-fsanitize-recover=address`), `abort_on_error=1` (make a core file), `detect_stack_use_after_return=1`, `symbolize=1`, `log_path=file`. `ASAN_OPTIONS=help=1 ./demo` lists all.
- ASan does not find reads of uninitialized memory. It does not find overflows inside one object (a field overflowing into the next field of the same struct).
- ASan and Valgrind cannot be used together on one run. ASan cannot be combined with ThreadSanitizer or MemorySanitizer.
- If an overflow stays inside a struct, use the struct design (separate fields with padding) or compile-time checks.
- Source: https://clang.llvm.org/docs/AddressSanitizer.html (fetched: bug list, flags, `detect_leaks`, about 2x slowdown)


## 5. LeakSanitizer (LSan)
- LSan runs at program exit (as part of ASan on Linux) and reports blocks that no pointer reaches.
```
==...==ERROR: LeakSanitizer: detected memory leaks
Direct leak of 96 byte(s) in 2 object(s) allocated from:
    #0 ... in malloc
    #1 ... in kv_parse parser.c:57
Indirect leak of 9 byte(s) in 4 object(s) ...
SUMMARY: AddressSanitizer: 110 byte(s) leaked in 10 allocation(s).
```
- A direct leak is a block that nothing points to. An indirect leak is a block reachable only from a leaked block (free the parent and fix both).
- A still-reachable block at exit (a global pointer) is not a leak for LSan. Valgrind reports it as `still reachable`.
- LSan needs `ptrace`-like access in some containers. If you see "LeakSanitizer has encountered a fatal error", run with `ASAN_OPTIONS=detect_leaks=0` or fix the container permissions.
- For long-running programs, a leak check at exit is not enough. Watch the memory use over time (`/proc/PID/status`, `valgrind --tool=massif`).


## 6. UndefinedBehaviorSanitizer (UBSan)
```bash
gcc -std=c23 -g -fsanitize=undefined -fno-sanitize-recover=undefined -o x x.c
```
- It adds run-time checks for undefined operations. It prints a message with file and line:
```
exercises/signed_overflow.c:8:9: runtime error: signed integer overflow: 2147483647 + 1 cannot be represented in type 'int'
exercises/signed_overflow.c:9:21: runtime error: shift exponent 33 is too large for 32-bit type 'int'
```
  (Output of the project code.)
- By default UBSan prints and continues. `-fno-sanitize-recover=undefined` makes it stop on the first error, which is better in tests (the exit status is not 0).
- Useful groups: `-fsanitize=undefined` (many checks), single checks `signed-integer-overflow`, `shift`, `null`, `alignment`, `bounds`, `float-cast-overflow`, `bool`, `enum`, `vptr` (C++). Clang also has `unsigned-integer-overflow` and `implicit-conversion` (not in `undefined`; unsigned overflow is defined in C, but often a bug).
- `UBSAN_OPTIONS=print_stacktrace=1` adds a stack trace.
- `-ftrapv` and `-fwrapv` change signed overflow handling: `-fwrapv` makes it defined wrap-around (it hides bugs and costs optimizations).
- Detailed treatment of undefined behavior is covered elsewhere. Here: run every test with UBSan.
- Source: https://gcc.gnu.org/onlinedocs/gcc/Instrumentation-Options.html (not fetched) and https://clang.llvm.org/docs/UndefinedBehaviorSanitizer.html (not fetched)


## 7. Other sanitizers (short)
- ThreadSanitizer (`-fsanitize=thread`): finds data races. Slows by 5 to 15 times. Use it for every threaded program.
- MemorySanitizer (`-fsanitize=memory`, Clang only): finds uninitialized reads. It needs every library in the process instrumented, so it is harder to use than Valgrind on Linux.
- Hardware-assisted ASan (HWASan) on AArch64, and `-fsanitize=safe-stack`, `cfi` (control-flow integrity) in Clang are production hardening tools.
- Source: https://clang.llvm.org/docs/ThreadSanitizer.html and https://clang.llvm.org/docs/MemorySanitizer.html (not fetched)


## 8. Valgrind Memcheck
```bash
gcc -std=c23 -g -O0 -o un exercises/uninitialized.c
valgrind --leak-check=full --show-leak-kinds=all --track-origins=yes --error-exitcode=1 ./un
```
- Memcheck runs the unchanged binary on a virtual CPU and tracks every byte: addressable or not, initialized or not. It is 20 to 50 times slower (from my experience, not checked against the manual).
- Its report for the project code:
```
==2840993== Conditional jump or move depends on uninitialised value(s)
==2840993==    at 0x109193: main (uninitialized.c:11)
```
  `--track-origins=yes` adds where the value came from (slower).
- Valgrind finds uninitialized reads that ASan misses. ASan is faster and finds stack and global overflows that Valgrind misses.
- Output summary: `definitely lost` (a real leak), `indirectly lost`, `possibly lost` (an interior pointer only), `still reachable` (a pointer exists at exit).
- Other tools in the suite: `helgrind` and `drd` (threads), `massif` (heap profile), `callgrind` (profile).
- Valgrind needs debug info (`-g`) for line numbers. It does not work well with some optimized code or with ASan together.
- Source: https://valgrind.org/docs/manual/mc-manual.html (not fetched)


## 9. Static analysis and compiler hardening
- `gcc -fanalyzer` (GCC 10 and newer) follows paths in a function and across calls in one file. It reports double free, use after free, leaks, null dereference. It works best for C. It can be slow and can give false positives.
- `clang --analyze` or `scan-build make` is the Clang static analyzer. `clang-tidy` has many checks (`bugprone-*`, `cert-*`, `clang-analyzer-*`).
- `cppcheck` is a separate, simple tool.
- Compiler flags that make bugs louder at run time:
  - `-D_FORTIFY_SOURCE=2` (or `3` with GCC 12 and newer) with `-O1` or more: checks lengths in `memcpy`, `strcpy`, `snprintf` and so on when the compiler knows the buffer size.
  - `-fstack-protector-strong`: a canary value detects stack smashing on return.
  - `-fstack-clash-protection`, `-fcf-protection`, `-fPIE -pie`, `-Wl,-z,relro,-z,now` (full RELRO).
  - `-ftrivial-auto-var-init=zero` (GCC 12, Clang 8) zeroes locals. It hides uninitialized bugs: use it as a mitigation in production, not in tests.
- Source: https://gcc.gnu.org/onlinedocs/gcc/Static-Analyzer-Options.html and https://gcc.gnu.org/onlinedocs/gcc/Instrumentation-Options.html (not fetched)


## 10. Assertions and defensive checks
- `assert(cond)` (in `<assert.h>`) aborts with file and line when `cond` is false. It is removed when `NDEBUG` is defined. Use it for programmer errors (a violated precondition), never for input errors.
- `static_assert(cond)` checks at compile time.
- Do not put side effects in an assert: `assert(read_byte() == 0)` disappears with `-DNDEBUG`.
- For input errors return a status and handle it. The parser in this module returns `kv_status`.
- Print diagnostics to `stderr`. Print the values that matter: lengths, counts, offsets.


## 11. The planted faults: what to look for
The parser reads a message with this format:
```
"KV" version(1) count(1)  then count entries:
    key_len(1)  key[key_len]  value_len(2, big-endian)  value[value_len]
```
Rules: `key_len` is 1 to 255. Every length must fit in the remaining bytes. After the last entry no byte may remain. The parser returns a status and fills a `kv_message` that owns heap memory.
The three faults in `project/parser.c` (find them yourself first):
1. A bounds check for the value length is off by one. The fault shows as an over-read of one byte (ASan: `heap-buffer-overflow`, READ) and as a wrong status in the unit test `test_value_longer_than_data`.
2. The error path frees the `entries` array but not the keys and values (a leak). The fault shows with LeakSanitizer and Valgrind, not in the plain unit tests. A fuzzer finds it at once, because most random inputs are invalid.
3. `kv_find` compares only the length of the stored key (`strncmp`), so `kv_find(m, "agex")` matches `age`. The fault shows in `test_find`.
- The checks in the fixed `kv_parse` are the standard pattern for a binary parser:
```c
if (key_len > len - pos || len - pos - key_len < 2) {   /* key and the 2-byte length must fit */
    status = KV_TRUNCATED;
}
...
if (value_len > len - pos) {                              /* write it as "need <= remaining" */
    status = KV_TRUNCATED;
}
```
  Write comparisons as `need > remaining` where `remaining = len - pos` is computed after you know `pos <= len`. Never write `pos + need > len`: the addition can overflow for large `need`.
- On any failure, free everything you allocated so far, in one place. The module keeps the finished entries in `message` and one entry in a local `entry`. The failure path calls `kv_destroy(&message)`.
- `kv_destroy` is safe to call twice and on an empty message. After it the struct is all zero.


## 12. Writing a libFuzzer harness
```c
#include <stddef.h>
#include <stdint.h>
#include "../parser.h"

int LLVMFuzzerTestOneInput(const uint8_t *data, size_t size)
{
    kv_message message;
    if (kv_parse(data, size, &message) == KV_OK) {
        (void)kv_find(&message, "a");
        kv_destroy(&message);
    }
    return 0;
}
```
- The fuzzer calls `LLVMFuzzerTestOneInput` many times with mutated inputs. It watches code coverage and keeps inputs that reach new code. The sanitizers turn silent memory errors into crashes that the fuzzer sees. Return 0 always (other values are reserved).
- Rules for a good harness: no global state that grows; no randomness; no printing; no files; deterministic; fast (well under a millisecond); free everything you allocate (leaks are reported); never call `exit`.
- The fuzz target calls only the code under test. The function under test must not need a `main`.
- Build and run (module Makefile):
```bash
clang -std=c23 -g -O1 -fno-omit-frame-pointer -fsanitize=fuzzer,address,undefined \
    -o build/fuzz_parser fuzz/fuzz_parser.c parser.c
mkdir -p build/corpus && cp fuzz/corpus/* build/corpus/
./build/fuzz_parser build/corpus -max_total_time=30 -artifact_prefix=build/
```
- `-fsanitize=fuzzer` links the libFuzzer `main`. Add `address` and `undefined` to catch memory errors and undefined behavior. Do not put the fuzzer flag on the object files that you also use in the normal build.
- The first argument is the corpus folder. The fuzzer reads all files there and writes new interesting inputs back, so copy the seeds into a work folder (the Makefile does) and keep `fuzz/corpus` clean.
- Useful options: `-max_total_time=N` (seconds), `-runs=N` (executions; `-runs=0` only runs the corpus, good for regression tests in CI), `-max_len=N`, `-timeout=N` (seconds per input), `-jobs=N -workers=N` (parallel), `-dict=file` (tokens such as `"KV"`), `-seed=N`, `-artifact_prefix=dir/`, `-merge=1 new_corpus old_corpus` (minimize), `-minimize_crash=1 crash-file` (shrink a crashing input), `-detect_leaks=0` (turn leak checks off).
- On a failure the fuzzer prints the report of the sanitizer and writes the input to `crash-<hash>`, `leak-<hash>`, `timeout-<hash>` or `oom-<hash>`. Reproduce it with `./build/fuzz_parser build/crash-HASH` and debug it with `gdb --args ./build/fuzz_parser build/crash-HASH`.
- Read the status lines: `#1234 NEW cov: 120 ft: 150 corp: 30/500b exec/s: 40000`. `cov` is the number of covered blocks, `corp` the corpus size, `exec/s` the speed. If `cov` stops growing, add seeds or a dictionary.
- Seeds: put small valid inputs in the corpus (`fuzz/corpus/*.bin`). They teach the fuzzer the format (magic bytes, structure). A fuzzer without seeds finds the magic `KV` by luck and slowly.
- Turn a found crash into a unit test: add the input as a byte array in `tests/test_parser.c` and assert the status. Keep the file in a regression corpus.
- Where to fuzz: parsers, decoders, deserializers, anything that reads untrusted bytes. Fuzzing is not for code that needs a network or a database.
- In this module (checked by running): on the starter code with `kv_destroy` finished, the fuzzer reports the leak in the first seconds; with the leak fixed it reports the one-byte heap over-read (`READ of size 2`, `heap-buffer-overflow`) within 30 seconds; with all faults fixed it runs 30 seconds without a finding (about 11 million runs).
- Source: https://llvm.org/docs/LibFuzzer.html (fetched: harness signature, `-fsanitize=fuzzer,address`, `-max_total_time`, `-runs`, corpus folder, `crash-<sha1>` files)


## 13. A test strategy that uses all the tools
1. Unit tests for the logic (fast, run always).
2. The same tests under ASan + UBSan + LSan in CI (`make asan`).
3. The same tests under Valgrind now and then (`make valgrind`) for uninitialized reads.
4. A fuzz run of a few minutes on each merge for parsers; a long run (hours) nightly. Keep the corpus in the repository or in CI storage.
5. A regression test for each bug that was found.
- In the tests of this module, each input is copied into an exactly sized heap block (`exact_copy`). A read past the end then hits a redzone and ASan reports it. A test that passes a pointer into a bigger array hides over-reads.
- `make test` also runs `tests/check_exercises.sh`. It builds each exercise with the right tool and checks that the tool reports the expected error. This proves that your toolchain works.


## 14. Debugging tips for common situations
- Crash with no message: run under GDB (`run`, then `bt`). Or compile with ASan.
- Hang: attach GDB (`gdb -p PID`), `bt`. Look for a loop or a lock.
- Wrong output only in release builds: suspect undefined behavior or an uninitialized variable. Run with UBSan and Valgrind. Compare `-O0` and `-O2`.
- Works on your machine only: check uninitialized memory, `sizeof` and endianness assumptions, and compiler differences.
- Random crash far from the cause: memory corruption. Use ASan, then a watchpoint on the corrupted field.
- Heap corruption message from glibc (`malloc(): corrupted top size`, `free(): invalid pointer`, `double free detected`): use ASan to find the first bad write.
- Intermittent failure: suspect a data race or uninitialized value. Use TSan or Valgrind. Log with timestamps.
- Use `git bisect` to find the commit that introduced a bug when a test can tell good from bad.
- `rr` (record and replay) debugs non-deterministic failures by replaying one recorded run. It needs a supported CPU and kernel setting.


## Coming from another language
- Java, Python: a bad index throws an exception at the line of the error. In C the program may keep running with damaged memory, so tools like ASan add the check that the language does not have.
- Go: the race detector is `-race`; in C use ThreadSanitizer. `go test -fuzz` is the same idea as libFuzzer.
- Rust: safe Rust gives these checks at compile time. For `unsafe` code and C libraries, the same sanitizers and fuzzers (`cargo fuzz` uses libFuzzer) apply.


## Project tasks
1. `kv_destroy` and `kv_status_text` (`TODO(1)` in `parser.c`). Free all keys, values and the entries array and reset the struct; return the seven status texts. Tests: `test_valid_message`, `test_status_text`; a missing `kv_destroy` shows as leaks under `make asan`.
2. Fix the over-read (fault 1). Run `make asan` and read the report (the line is in `kv_parse`). Fix the check and run `make test`. Tests: `test_value_longer_than_data`, `test_every_truncation`.
3. Fix the leak (fault 2). Run `make asan` or `make valgrind`, read the leak report, fix the error path. Run `make fuzz-run` and see that the fuzzer found it before your tests did.
4. Fix `kv_find` (fault 3). Tests: `test_find`.
5. Exercises (no TODO). For each file in `exercises/`, build it with the tool named in `tests/check_exercises.sh`, read the report, and write down the line that causes the error. `make test` runs these checks. Use GDB with a watchpoint on `exercises/watch_me.c`.
6. Fuzz (no TODO). With the three faults fixed, run `make fuzz-run` for 30 seconds. Then break something on purpose (remove a length check) and see how fast the fuzzer finds it. Turn the crash file into a unit test.


## Run the tests
```bash
cd solution
make test      # expect: 44 passed, 0 failed, then 5 passed, 0 failed
make asan      # expect: 44 passed, 0 failed (no sanitizer report)
make valgrind  # expect: no errors, "All heap blocks were freed -- no leaks are possible"
make fuzz-run  # 30 seconds, no crash
```
In `project/`, `make test` shows failing checks until you finish the tasks (`33 passed, 11 failed` at the start).


## Common mistakes
- You debug an optimized build and cannot see variables.
- You run ASan but do not link with `-fsanitize=address`, or you mix sanitized and unsanitized objects.
- You test with an input that is a slice of a bigger buffer, so an over-read is not seen.
- You put the harness `main` in the library and fight with two `main` functions.
- You leave leaks in the harness: the fuzzer stops at the first leak.
- You write `pos + need > len` and overflow for a huge `need`.
- You treat a sanitizer warning as noise.
- You use `-fno-sanitize-recover` in tests but not in CI, and see different results.


## Going further
- Add a dictionary file with `"KV"` and run the fuzzer with `-dict=`. Compare the coverage after 30 seconds.
- Write a harness for `parse_int` and fuzz it with differential testing against `strtol`.
- Run the exercises with Clang (`-fsanitize=address`) and compare the reports with GCC.
- Use `-fsanitize=memory` with Clang on `exercises/uninitialized.c` (it needs no other libraries here).
- Build the tests with `-fsanitize=thread` after you add a thread that calls `kv_parse` on shared data.


## Verification status
Run on 2026-12-14 with GCC 14.2.0, Clang 19.1.7 (libFuzzer), Valgrind 3.x, GDB (Debian 13, glibc 2.41):
- `cd solution && make test`: `44 passed, 0 failed`, then `5 passed, 0 failed`; no warnings with `-std=c23 -Wall -Wextra -Wpedantic`.
- `cd solution && make asan`: `44 passed, 0 failed`; no sanitizer report.
- `cd solution && make valgrind`: no errors, `All heap blocks were freed -- no leaks are possible`.
- `cd project && make test`: builds; `33 passed, 11 failed` (TODO(1) not done). `make asan` reports `heap-buffer-overflow`. `make fuzz-run`: LeakSanitizer reports leaks from the first corpus run.
- A scratch copy of `project/` with only `kv_destroy` implemented: `make fuzz-run` (30 s) found the leak; after fixing fault 1 only, still the leak; with fault 2 fixed and fault 1 left, it found `heap-buffer-overflow READ of size 2` and wrote a `crash-` file; with the faults fixed in `solution/`: `Done 11864886 runs in 31 second(s)`, no finding.
- GDB batch run on `exercises/watch_me.c`: the watchpoint on `acct.balance` stopped in `__strncpy_avx2` with `Old value = 100`, `New value = 1852795949`.
- `exercises/*`: ASan reported `heap-buffer-overflow`, `heap-use-after-free`, leaks; UBSan reported `signed integer overflow` and `shift exponent 33 is too large`; Valgrind reported `Conditional jump or move depends on uninitialised value(s)`.
- `diff -r solution/tests project/tests` and `diff -r solution/fuzz project/fuzz`: identical.
- NOT RUN: GCC 15, `-fsanitize=memory`, `-fsanitize=thread`, `scan-build`, `clang-tidy`, `-fanalyzer`, `rr`, `-fprofile` coverage reports, AFL++.
- NOT CHECKED against a source: the speed factors for TSan and Valgrind, the exact option names `-ftrivial-auto-var-init` versions, `-D_FORTIFY_SOURCE=3` in GCC 12, the exact list of UBSan sub-checks, the claim that ASan finds no intra-object overflow.


## Sources
Checked with WebFetch on 2026-12-14:
- https://llvm.org/docs/LibFuzzer.html: `LLVMFuzzerTestOneInput`, build flags, `-max_total_time`, `-runs`, corpus folder, `crash-<sha1>`, `leak-<sha1>`, `timeout-<sha1>`, `-artifact_prefix`.
- https://clang.llvm.org/docs/AddressSanitizer.html: bug list, `-fsanitize=address`, `-fno-omit-frame-pointer`, `-O1`, `ASAN_OPTIONS` (`detect_leaks`, `detect_stack_use_after_return`), about 2x slowdown.
Checked by running tools (GCC 14.2, Clang 19.1, Valgrind, GDB on glibc 2.41): all reports shown in sections 2, 4, 5, 6, 8 and 12, the fuzzer runs and the unit test counts.
Listed, not fetched (treat as unchecked):
- https://sourceware.org/gdb/current/onlinedocs/gdb.html
- https://clang.llvm.org/docs/UndefinedBehaviorSanitizer.html
- https://clang.llvm.org/docs/ThreadSanitizer.html
- https://clang.llvm.org/docs/MemorySanitizer.html
- https://gcc.gnu.org/onlinedocs/gcc/Instrumentation-Options.html
- https://gcc.gnu.org/onlinedocs/gcc/Static-Analyzer-Options.html
- https://valgrind.org/docs/manual/mc-manual.html
- https://github.com/google/sanitizers/wiki/AddressSanitizer
My own design: the key-value format, the planted faults, the exercises, the test and fuzz targets.

Content without a source is the author's own design.
