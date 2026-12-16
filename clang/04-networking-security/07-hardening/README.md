# Hardening C Programs: Compiler and Linker Defenses

> **Level:** Intermediate · **Time:** 4-5 hours · **Tested with:** ISO C23 (`-std=c23`) on Linux x86-64, GCC 14.2, GNU binutils (`readelf`, `objdump`) and glibc 2.41

> This lab is for authorized, local use only.

> The program `vuln_harden.c` has real memory bugs and a lab build with all defenses off. Build and run it only on your own computer. This module shows how to measure and turn on defenses. It does not teach how to write an attack, and the tests only check that the defenses stop or report the bad input.

## What you will build

You build one vulnerable program in three ways: a lab build with no defenses, a build with only a stack canary, and a fully hardened build. You fill in the hardening flags in a Makefile. You write two small safe functions that replace an unbounded read and an unbounded `sprintf`. The tests inspect the binaries with `readelf` and `objdump` (a checksec-style check) and run them with oversized input to see what each build does.

## What you will learn

- Explain what a stack canary, non-executable stack, PIE, RELRO, FORTIFY_SOURCE, stack-clash protection, and CET do.
- Choose the compiler and linker flags for each defense.
- Check the defenses of a binary with `readelf` and `objdump`.
- Show that a defense stops an unbounded copy at run time.
- Replace unbounded input and formatting calls with bounded ones.
- Explain what hardening cannot do.

## Before you start

### Skills you need

- You can write C with arrays, pointers, and string functions.
- You know that writing past the end of an array is undefined behavior (UB).
- You can use `make` and read a Makefile with variables.
- You can run a shell command and read its exit code.

### Setup

1. Install the tools. You need `gcc` 14 or newer, GNU `make`, binutils (`readelf`, `objdump`), a POSIX shell, and Linux on x86-64. The CET check needs an x86-64 target. No Internet is needed.
   ```
   cd project
   make test        # builds all variants, checks them, fails until the tasks are done
   make             # builds vuln_lab, vuln_canary, vuln_hard, vuln_hard.o
   make check       # prints the readelf summary for vuln_hard
   make clean
   ```
2. Try the builds by hand:
   ```
   echo ok | ./vuln_hard read              # prints: you typed: ok
   ./vuln_hard fmt short                   # prints: Input: short
   printf '%0200d' 0 | ./vuln_canary read  # aborts: stack smashing detected
   ```
3. Lab compile line of `vuln_lab` (defenses off): `-O0 -U_FORTIFY_SOURCE -fno-stack-protector -no-pie -z execstack`.

**How to read the theory sections.** Each section ends with a Source line. Sources are listed, not re-read for this module. Behavior that was seen on the lab computer is marked "observed". Things not tested are marked "not confirmed".

## 1. Why we harden
1. Memory bugs in C (overflow, use after free, bad format string) cannot be removed by a flag. The first defense is correct code: bounded copies, checked sizes.
2. Hardening makes a bug harder to use and easier to see. A defense turns silent corruption into a clean stop (a crash with a message). This protects users and helps developers.
3. Defenses are layers. Each layer blocks one step of a typical attack: write over the return address, run data as code, guess an address, change a table of pointers, jump to a wrong instruction.
4. Layers have a cost: size and speed. For most programs the cost is small (a few percent). Measure it for your own program.
5. Distributions turn on some flags by default (for example PIE). The defaults differ between distributions and versions. Always set the flags you need in your build file, and check the result with a tool.
Source: https://owasp.org/www-community/vulnerabilities/Buffer_Overflow ; https://gcc.gnu.org/onlinedocs/gcc/Instrumentation-Options.html . Default flags of one distribution: not confirmed for other systems.

## 2. The lab bug and the safe version
1. `vuln_harden.c` has two bugs. `read` mode uses `scanf("%s", buf)` into a 64-byte array: `%s` has no width, so it reads until white space. `fmt` mode uses `sprintf` into a 64-byte array: it does not know the size.
2. The old function `gets()` was removed from the language in C11, so it does not compile in C23. `scanf("%s")` is an equally unsafe replacement and compiles, so it keeps the lesson.
3. The safe replacement reads at most `size - 1` bytes, terminates the string, and returns the count:
```c
ssize_t read_input(int fd, char *buf, size_t size)
{
    if (!buf || size == 0)
        return -1;
    ssize_t n = read(fd, buf, size - 1);
    if (n < 0)
        return -1;
    buf[n] = '\0';
    return n;
}
```
4. For formatted text use `snprintf` and test the result. It returns the length that it wanted to write, so `n >= size` means truncation:
```c
int n = snprintf(buf, size, "Input: %s", input);
return n >= 0 && (size_t)n < size ? 0 : -1;
```
5. For `scanf` write the width: `scanf("%63s", buf)` for a 64-byte buffer. The width counts without the terminator.
6. Hardening is a second line. The tests also run the safe program (`safe_demo`) with 200 bytes of input and expect `read 63 bytes`.
Source: https://en.cppreference.com/w/c/io/fscanf ; https://en.cppreference.com/w/c/io/fprintf ; https://man7.org/linux/man-pages/man2/read.2.html . Removal of `gets` in C11: https://www.open-std.org/jtc1/sc22/wg14/www/docs/n3220.pdf (Annex K and 7.23 do not list it; not confirmed in detail).

## 3. Stack canary (`-fstack-protector-strong`)
1. A function stores a secret value (the canary) between its local arrays and the saved return address. Before the function returns, it compares the value. If it changed, the program calls `__stack_chk_fail` and stops with `*** stack smashing detected ***`.
2. A linear overflow of a local array must pass the canary to reach the return address. The canary stops it before the return.
3. Flags: `-fstack-protector` protects functions with char arrays of 8 bytes or more. `-fstack-protector-strong` also protects functions with any local array and functions whose locals have their address taken. `-fstack-protector-all` protects every function. Use `-strong` as the normal choice.
4. The canary does not protect other data in the same frame (the compiler places arrays near the canary to reduce this), and it does not stop a bug that writes at a chosen offset without crossing it.
5. Check in the binary: `readelf -sW prog | grep __stack_chk_fail`. Observed: the lab build has none, the canary and hard builds have it.
6. Observed in this module: `printf '%0200d' 0 | ./vuln_canary read` prints `*** stack smashing detected ***` and aborts.
```
CANARY := -O0 -U_FORTIFY_SOURCE -fstack-protector-strong -no-pie
```
Source: https://gcc.gnu.org/onlinedocs/gcc/Instrumentation-Options.html (`-fstack-protector-strong`).

## 4. Non-executable stack (NX, `-z noexecstack`)
1. The processor can mark memory pages as not executable. Then data on the stack or heap cannot run as code.
2. The ELF header `PT_GNU_STACK` tells the kernel if the stack needs to be executable. `readelf -lW prog | grep GNU_STACK` shows `RW` (good) or `RWE` (bad).
3. Modern toolchains set `RW` by default. The lab build forces `-z execstack` to show the bad case.
4. NX does not stop attacks that reuse existing code. That is why we need the next layers.
5. Observed: `vuln_lab` shows `GNU_STACK ... RWE`. `vuln_hard` shows `RW`.
```
LINK := -Wl,-z,noexecstack
```
Source: https://man7.org/linux/man-pages/man1/ld.1.html ; https://refspecs.linuxfoundation.org/LSB_5.0.0/LSB-Core-generic/LSB-Core-generic/progheader.html (program headers).

## 5. Position-independent executable and ASLR (`-fPIE -pie`)
1. Address Space Layout Randomization (ASLR) places the stack, heap, and libraries at random addresses at each start. It is a kernel feature.
2. A normal executable has a fixed load address, so its code is always at the same place. A position-independent executable (PIE) can load at a random address, so ASLR covers the program code too.
3. Compile with `-fPIE` and link with `-pie`. The ELF type is then `DYN`. A fixed binary has type `EXEC`.
4. Check: `readelf -h prog | grep Type`. Observed: `vuln_lab` is `EXEC`, `vuln_hard` is `DYN`.
5. ASLR is weakened by any leak of an address. It is not a fix for a bug.
6. The setting of the kernel: `/proc/sys/kernel/randomize_va_space` (value 2 is full randomization). Not changed by this module.
```
PIE := -fPIE -pie
```
Source: https://gcc.gnu.org/onlinedocs/gcc/Code-Gen-Options.html (`-fPIE`) ; https://man7.org/linux/man-pages/man5/proc.5.html (`randomize_va_space`).

## 6. RELRO and BIND_NOW (`-Wl,-z,relro,-z,now`)
1. The dynamic linker fills a table of function addresses (the global offset table, GOT) when the program runs. If the table stays writable, a bug can change an entry and redirect a call.
2. Partial RELRO (`-z relro`) makes some data sections read-only after start-up, but lazy binding keeps the function part of the GOT writable.
3. Full RELRO adds `-z now`. All symbols are resolved at start, and then the whole GOT is read-only. The cost is a slightly slower start.
4. Check: `readelf -lW prog | grep GNU_RELRO` and `readelf -d prog | grep BIND_NOW`. Both must be there for full RELRO.
5. Observed: `vuln_hard` has both.
```
LINK := -Wl,-z,relro,-z,now -Wl,-z,noexecstack
```
Source: https://man7.org/linux/man-pages/man1/ld.1.html (`-z relro`, `-z now`).

## 7. FORTIFY_SOURCE (`-D_FORTIFY_SOURCE=3`)
1. With optimization on, glibc replaces many functions (`memcpy`, `strcpy`, `sprintf`, `read`, and so on) with checking versions (`__memcpy_chk`, `__sprintf_chk`). The checking version knows the size of the destination object and stops with `*** buffer overflow detected ***` if the call would write more.
2. It needs optimization (`-O1` or more). At `-O0` nothing is replaced.
3. Level 1 and 2 check what the compiler knows at compile time with `__builtin_object_size`. Level 3 (GCC 12 and later, glibc 2.33 and later) also uses `__builtin_dynamic_object_size`, so it checks more cases whose size is known only at run time. It can cost a little more speed.
4. The compiler also warns when it can see the overflow at compile time. The Makefile of this module adds `-Wno-attribute-warning` and two other `-Wno-` flags for the lab file only, so the build log stays clean.
5. Check: `readelf -sW prog | grep _chk`. Observed: `vuln_hard` contains `__sprintf_chk`.
6. Observed: `./vuln_hard fmt <200 characters>` prints `*** buffer overflow detected ***` and aborts.
7. FORTIFY does not check `scanf("%s")` into an array. That is why the canary test uses `read` mode and the FORTIFY test uses `fmt` mode.
```
FORTIFY := -O2 -D_FORTIFY_SOURCE=3
```
Source: https://www.gnu.org/software/libc/manual/html_node/Source-Fortification.html ; https://gcc.gnu.org/onlinedocs/gcc/Object-Size-Checking.html . Level 3 requirements: not confirmed against release notes.

## 8. Stack clash protection (`-fstack-clash-protection`)
1. A stack clash is an attack where a huge stack allocation (a very large local array or `alloca`) jumps over the guard page between the stack and another memory area. Then the program uses memory that belongs to something else.
2. With the flag, the compiler adds probes: it touches each page of a large allocation in order. The guard page is hit, and the program stops with a segmentation fault.
3. The cost is small and it only affects functions with large frames.
4. This module does not test the effect with a run. The Makefile includes the flag, and the build must succeed with it. Run-time effect: NOT RUN.
5. Avoid large local arrays anyway. Use the heap or a static buffer for big data.
```
CET := -fcf-protection=full -fstack-clash-protection
```
Source: https://gcc.gnu.org/onlinedocs/gcc/Instrumentation-Options.html (`-fstack-clash-protection`).

## 9. Control-flow protection (`-fcf-protection=full`)
1. Intel Control-flow Enforcement Technology (CET) has two parts. Indirect Branch Tracking (IBT): an indirect jump or call must land on a special `endbr64` instruction. Shadow stack (SHSTK): a second, protected stack keeps return addresses and the CPU compares them.
2. The compiler flag `-fcf-protection=full` puts `endbr64` at function starts and marks the object file as CET-ready.
3. The protection works only if the CPU, kernel, libc, and the program all support it. If one part does not, the marks are ignored. The flag is harmless on old systems.
4. Check the object file: `readelf -n vuln_hard.o` shows `x86 feature: IBT, SHSTK`. Check the code: `objdump -d vuln_hard | grep endbr64`.
5. Observed: the object file has the marks. The final linked program on the lab computer did not keep the IBT and SHSTK marks (the linker keeps a mark only if all linked objects have it, and one start-up file may not). The reason was not confirmed. The test therefore checks the object file and the `endbr64` instructions.
6. On a CPU without CET, the flag has no effect at run time. This module does not test enforcement. NOT RUN.
7. On other CPU families (ARM) the matching features are called BTI and pointer authentication (`-mbranch-protection`). Not used here.
Source: https://gcc.gnu.org/onlinedocs/gcc/Instrumentation-Options.html (`-fcf-protection`) ; https://docs.kernel.org/arch/x86/shstk.html (shadow stack in the kernel; not confirmed in detail).

## 10. Checking a binary (checksec by hand)
1. The tool `checksec` prints the status of the defenses. You can get the same facts from binutils, and the tests do it.
2. The list of checks in `tests/run.sh`:
```
readelf -h  prog | grep Type              # DYN means PIE
readelf -lW prog | grep GNU_STACK         # RW, not RWE
readelf -lW prog | grep GNU_RELRO         # present
readelf -d  prog | grep BIND_NOW          # present: full RELRO
readelf -sW prog | grep __stack_chk_fail  # canary used
readelf -sW prog | grep _chk              # FORTIFY used
readelf -n  prog.o | grep -E 'IBT|SHSTK'  # CET marks (object file)
objdump -d  prog | grep endbr64           # landing pads
```
3. A symbol can be present although a function does not use it. The check shows that the binary contains the protection, and the run-time test shows that it works. Do both.
4. Strip does not remove the dynamic symbols that these checks use, but a statically linked program has no `_chk` import. Adjust the checks for static builds.
5. `make check` prints these lines for `vuln_hard`.
Source: https://man7.org/linux/man-pages/man1/readelf.1.html ; https://man7.org/linux/man-pages/man1/objdump.1.html .

## 11. All flags together
1. The hardened build of this module:
```
HARDEN := -fstack-protector-strong -O2 -D_FORTIFY_SOURCE=3 -fPIE -pie \
          -Wl,-z,relro,-z,now -Wl,-z,noexecstack \
          -fcf-protection=full -fstack-clash-protection
```
2. Put the flags in the Makefile as variables. Name each variable after the defense, as in this module. A reader then sees which flag is for which purpose.
3. Compile and link must use matching flags. `-fPIE` is a compile flag, `-pie` is a link flag. Give `CFLAGS` and `LDFLAGS` the right ones when you compile and link in two steps.
4. Warning flags that help: `-Wall -Wextra -Wformat=2 -Wformat-security -Wstack-protector`. They find format-string bugs and unprotected functions at compile time.
5. Add the flags to the whole project, libraries included. A library that is built without them is a weak point.
6. Debug builds with `-O0` have no FORTIFY. Run your tests with the release flags as well.
Source: https://gcc.gnu.org/onlinedocs/gcc/Warning-Options.html ; https://best.openssf.org/Compiler-Hardening-Guides/Compiler-Options-Hardening-Guide-for-C-and-C++.html (OpenSSF guide, a good list of flags).

## 12. Sanitizers are not hardening
1. ASan and UBSan (`-fsanitize=address,undefined`) find bugs in tests. They change the program a lot and use more memory. They are not meant for production.
2. Hardening flags are cheap and stay in the release build. Sanitizers are for development and continuous integration.
3. Use both: the sanitizer in tests finds the bug, the hardening limits the damage of the bugs that are left.
4. Do not combine ASan with `-fstack-protector` tests when you want to measure the canary: ASan reports first, and you do not see the canary message.
Source: https://clang.llvm.org/docs/AddressSanitizer.html .

## 13. What hardening cannot do
1. It does not fix logic errors, use after free, or a wrong bounds check.
2. A leak of an address (for example through a bad format string) can beat ASLR. A leak of the canary value can beat the canary.
3. A bug that changes only data (for example a flag `is_admin`) is not stopped.
4. Defenses can be combined by a determined person. The goal is to make the work harder and to stop the easy cases.
5. The right order of work: write bounded code, test with sanitizers, build with hardening flags, check the binary, and monitor crashes in production. A crash with `stack smashing detected` is a security signal. Treat it as one.
Source: author's summary. General reference: https://wiki.sei.cmu.edu/confluence/display/c/SEI+CERT+C+Coding+Standard .

## 14. How the tests work
1. `tests/test_input.c` tests `read_input` and `format_input` with pipes and checks that guard bytes next to the destination stay intact.
2. `tests/run.sh` checks the lab build (EXEC, `RWE`, no canary), the hard build (DYN, `RW`, RELRO, BIND_NOW, canary symbol, `_chk` symbols, `endbr64`, object CET marks), and the object file marks.
3. It runs the programs with 200 bytes of input: the hard build prints `stack smashing detected` (read mode) and `buffer overflow detected` (fmt mode), the canary build prints `stack smashing detected`, and the lab build ends with a signal (exit code above 128).
4. Each run is wrapped in `sh -c`, so the shell does not print the crash message of the lab build.
5. The last check runs `safe_demo` with 200 bytes and expects `read 63 bytes`.
6. The result line is `N passed, M failed`, and the exit code is not zero on failure.
Source: the test files in this module.

## Coming from another language

- Java and Python: array access is checked by the runtime, so an overflow throws an exception. In C the compiler flags above are a partial replacement.
- Rust: safe code has the bounds checks. Unsafe code has the same dangers as C.
- Go: slices are bounds-checked. The flags in this module protect the C parts, for example in cgo.

## Project tasks

1. Stack protector: set `STACK := -fstack-protector-strong`. Tests: the hard build has `__stack_chk_fail` and stops long `read` input with `stack smashing detected`.
2. FORTIFY: set `FORTIFY := -O2 -D_FORTIFY_SOURCE=3`. Hint: FORTIFY needs optimization. Tests: `_chk` symbols and `buffer overflow detected` in `fmt` mode.
3. PIE: set `PIE := -fPIE -pie`. Tests: ELF type `DYN`.
4. Linker: set `LINK := -Wl,-z,relro,-z,now -Wl,-z,noexecstack`. Tests: `GNU_RELRO`, `BIND_NOW`, `GNU_STACK` is `RW`.
5. CET and stack clash: set `CET := -fcf-protection=full -fstack-clash-protection`. Tests: IBT and SHSTK marks in the object file, `endbr64` in the program.
6. `read_input` in `safe_input.c`: read at most `size - 1` bytes, terminate, return the count, return -1 for bad arguments. Tests: unit tests and `safe_demo` with 200 bytes.
7. `format_input` in `safe_input.c`: use `snprintf`, return 0 on success and -1 when the text does not fit or an argument is null. Tests: unit tests.

## Run the tests

```
cd solution
make test
```
Expected result for `solution/`: the unit test prints `14 passed, 0 failed`, and the whole run ends with `33 passed, 0 failed`. Exit code 0. In `project/` before you start, the build works and the run ends with failures (`18 passed, 15 failed` at the time of writing).

## Common mistakes

- Set `-D_FORTIFY_SOURCE` without `-O1` or higher: the flag has no effect.
- Use `-fPIE` at compile time and forget `-pie` at link time (or the other way).
- Test only the flags in the Makefile and not the binary. Always run the check commands.
- Test the canary with ASan on, and miss the canary message.
- Use `strncpy` as a "safe" copy and leave the string without a terminator.
- Think that hardening fixes the bug. It only limits the damage.

## Going further

- Write a script that prints a checksec-style table for any ELF file, using only `readelf`.
- Measure the run time of a loop-heavy program with and without the flags.
- Build with `-fstack-protector-all` and with `-fstack-protector-strong`, and compare the number of `__stack_chk_fail` calls in `objdump -d`.
- Add `-Wl,-z,separate-code` and see what changes in `readelf -lW`.

## Verification status

Re-run on 2026-12-16 with GCC 14.2, GNU Make 4.4 and GNU binutils on this machine:
- `cd solution && make test`: unit test `14 passed, 0 failed`, full run `33 passed, 0 failed`. Exit code 0. PASSED. The only lines with the word "warning" in the build log are the `-Wno-attribute-warning` flags on the compile lines.
- `cd solution && make clean`: run after the test.
- NOT RUN: `project/` tests (not repeated in this run) and `clang` builds (needs clang). The result that the author recorded stays in the list below.

Author's record:

Run on 2026-12-15 with GCC 14.2 and GNU binutils on Debian (Linux 6.12, x86-64):
- `cd solution && make test`: unit test `14 passed, 0 failed`, full run `33 passed, 0 failed`. No compiler warnings with `-std=c23 -Wall -Wextra -Wpedantic`.
- `cd project && make test`: builds, ends with `18 passed, 15 failed` as expected.
- NOT RUN: the effect of `-fstack-clash-protection`, CET enforcement on a CPU with CET, clang 19 builds, a real `checksec` tool, builds on non-x86 systems.
- Not confirmed: why the linked program loses the IBT and SHSTK marks on the lab computer.

## Sources

Sources listed, not re-read for this module. Statements marked "not confirmed" were not checked.
- https://gcc.gnu.org/onlinedocs/gcc/Instrumentation-Options.html , https://gcc.gnu.org/onlinedocs/gcc/Code-Gen-Options.html , https://gcc.gnu.org/onlinedocs/gcc/Warning-Options.html , https://gcc.gnu.org/onlinedocs/gcc/Object-Size-Checking.html (compiler flags)
- https://www.gnu.org/software/libc/manual/html_node/Source-Fortification.html (FORTIFY_SOURCE)
- https://man7.org/linux/man-pages/man1/ld.1.html , https://man7.org/linux/man-pages/man1/readelf.1.html , https://man7.org/linux/man-pages/man1/objdump.1.html (linker and binutils)
- https://en.cppreference.com/w/c/io/fscanf , https://en.cppreference.com/w/c/io/fprintf (scanf, snprintf)
- https://best.openssf.org/Compiler-Hardening-Guides/Compiler-Options-Hardening-Guide-for-C-and-C++.html (OpenSSF flag guide)
- https://docs.kernel.org/arch/x86/shstk.html (shadow stack)
- https://wiki.sei.cmu.edu/confluence/display/c/SEI+CERT+C+Coding+Standard (CERT C rules)
- https://owasp.org/www-community/vulnerabilities/Buffer_Overflow (overview)
Content that is the author's own design: the demo program, the build variants, and the test layout.
Content without a source is the author's own design.
