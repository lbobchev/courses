# Memory Safety in C: Find, Test, and Fix the Five Classic Weaknesses

> **Level:** Intermediate · **Time:** 4-6 hours · **Tested with:** ISO C23 (`-std=c23`); gcc 14.2 and gcc 15.3 (Docker `gcc:15`); glibc; AddressSanitizer (ASan) and UndefinedBehaviorSanitizer (UBSan)

**This lab is for authorized, local use only.** The starter code has five planted weaknesses. You find them and fix them. The module has no exploit code. Run the lab only on your own machine.

## What you will build

You get a small C library, `safelib`. It has five functions. Each function has one memory-safety weakness. The tests call each function with bad input. The tests run in a separate process for each case, under ASan and UBSan.

You fix the five functions until all tests pass. Then you add compiler and linker hardening flags to the `Makefile`. A script checks the finished binary with `readelf` and `objdump`.

## What you will learn

- Name the five weakness classes and their CWE (Common Weakness Enumeration) identifiers.
- Fix an out-of-bounds write, a use after free, an integer overflow before an allocation, a format string weakness, and an unterminated string.
- Write tests that make a sanitizer report the weakness.
- Build with the hardening flags of the OpenSSF guide and check the result.
- Explain what memory-safe languages and bounds-safe interfaces add to these defenses.

## Before you start

Prerequisites (skills):

- You can write C with pointers, arrays, `malloc`, and `free`.
- You can read a `Makefile` with the targets `test` and `clean`.
- You know what a stack and a heap are, at a basic level.

Setup:

1. Install `gcc` 14 or later (or `clang`), `make`, `readelf`, and `objdump`. The sanitizer libraries (`libasan`, `libubsan`) must be present.
2. Make sure that the sanitizers work. Build this test program with `gcc -std=c23 -fsanitize=address,undefined t.c -o t` and run it.
3. Go to the `solution` folder or the `project` folder. Run the commands below.

```sh
cd project           # or: cd solution
make test            # sanitizer build of the test driver, then the hardened binary check
make check-hardening # only the check of the hardened binary
make clean
```

4. To use another compiler, run `make test CC=clang`.

## 1. The five weaknesses and why they matter

Memory-safety weaknesses are the largest group in the CWE Top 25. The 2025 list (the newest list that this module could read in full) has these entries:

| Rank | CWE | Name |
|---|---|---|
| 5 | CWE-787 | Out-of-bounds Write |
| 7 | CWE-416 | Use After Free |
| 8 | CWE-125 | Out-of-bounds Read |
| 11 | CWE-120 | Buffer Copy without Checking Size of Input |
| 13 | CWE-476 | NULL Pointer Dereference |
| 14 | CWE-121 | Stack-based Buffer Overflow |
| 16 | CWE-122 | Heap-based Buffer Overflow |

The lab covers five weakness classes:

| Task | Function | Weakness | CWE |
|---|---|---|---|
| 1 | `list_pop` | A node is read after `free` | CWE-416 |
| 2 | `copy_name` | `strcpy` writes past the end of the destination | CWE-787, CWE-120 |
| 3 | `table_new` | A size product wraps, so the buffer is too small | CWE-190, CWE-680 |
| 4 | `log_format` | User text is used as a format string | CWE-134 |
| 5 | `read_label` | A copied string has no terminator | CWE-170, CWE-125 |
| 6 | `Makefile` | The binary has no hardening flags | (defense in depth) |

The effects are a crash (a denial of service), a leak of memory content, or a change of program flow. A fix removes the cause. A hardening flag only makes the use of a weakness harder. Do both.

Test code finds a weakness best when the test makes the sanitizer fire. A normal run of a program with an overflow often looks correct. A sanitizer run stops at the first bad access.

## 2. Spatial errors: reads and writes outside an object

A spatial error is an access outside the bounds of an object. The object can be on the stack, on the heap, or in static memory.

This code writes past the end of `dst` when `src` is long:

```c
int copy_name(char *dst, size_t dst_size, const char *src)
{
    strcpy(dst, src);
    return 0;
}
```

The function does not know how big `src` is. The caller does not get an error. Three rules prevent the weakness:

1. Pass the size of the destination with every pointer that the function writes to.
2. Check the length of the input against the size, and count the terminator.
3. Return an error. Do not truncate in silence, unless the caller asks for truncation.

The safe version uses `strnlen`. It never reads more than `dst_size` bytes of `src`:

```c
size_t len = strnlen(src, dst_size);
if (len >= dst_size) {
    return -1;
}
memcpy(dst, src, len + 1);
```

The test allocates `dst` on the heap with the exact size. A heap object has no spare bytes behind it. ASan puts a red zone after each heap object, so a write of one byte too many is a test failure. A stack buffer in a test can hide the same error, because the compiler may add padding.

Functions that are easy to misuse:

- `strcpy`, `strcat`, `sprintf`, and `gets` have no size argument. Do not use them. C11 removed `gets`.
- `strncpy` does not always write a terminator. Section 6 shows the effect.
- `memcpy` and `memmove` trust the length that you give them. Check the length first.

## 3. Temporal errors: use after free

A temporal error uses an object outside of its lifetime. A use after free reads or writes memory after `free`. The allocator can give that memory to another part of the program. The result is a wrong value, a crash, or a change in another object.

This code frees the node and then reads it:

```c
node *n = *head;
*head = n->next;
free(n);
*out = n->value;
```

The fix reads the value first:

```c
node *n = *head;
*out = n->value;
*head = n->next;
free(n);
```

Habits that prevent the error:

- Keep one owner for each object. The owner frees it.
- Read everything that you need from an object before you free it.
- Set a pointer to `nullptr` after `free` when the pointer lives on. C23 has `nullptr`.
- Do not return a pointer to a local variable.
- Do not free the same pointer two times (CWE-415). ASan reports this too.

ASan marks freed memory as "poisoned" and keeps it out of use for some time. A read from freed memory is then a report. A run without ASan often prints the correct value, and the bug stays hidden.

## 4. Integer overflow before an allocation

Unsigned integers in C wrap around at their maximum. Signed integer overflow is undefined behavior. Both can make a size too small:

```c
size_t total = count * elem_size;
unsigned char *data = malloc(total);
```

If `count` is `SIZE_MAX / 4 + 2` and `elem_size` is 4, the product is 4 after the wrap. The allocation is 4 bytes. The program then believes that it has `count` elements. The CWE name for the first step is CWE-190 (Integer Overflow or Wraparound). The chain that ends in a buffer overflow has its own entry, CWE-680.

C23 adds the header `<stdckdint.h>` with `ckd_add`, `ckd_sub`, and `ckd_mul`. Each function stores the result and returns `true` when the result does not fit:

```c
#include <stdckdint.h>

size_t total;
if (count == 0 || elem_size == 0 || ckd_mul(&total, count, elem_size)) {
    return nullptr;
}
```

Other ways to prevent the weakness:

- Use `calloc(count, size)`. It checks the product itself.
- Check with a division: `if (count > SIZE_MAX / elem_size)`.
- Set an upper limit for sizes that come from outside. A limit also stops a request for a huge allocation that does not wrap.
- Keep the types of sizes consistent. Use `size_t` for sizes. A conversion from a signed or narrow type is a source of errors. The compiler flag `-Wconversion` reports many of them.

## 5. Format string weaknesses

The first argument of `printf`, `snprintf`, and `syslog` is a format string. The function reads the conversion specifiers in it, for example `%x` and `%s`. If user text is the format string, the user controls these reads. This is CWE-134.

```c
char fmt[128];
snprintf(fmt, sizeof fmt, "event: %s", user_msg);
snprintf(out, out_size, fmt);
```

The second call has the weakness. The text `%x %x %x %s` in `user_msg` makes the function read arguments that the caller did not pass. The conversion `%n` can even write to memory. The fix has one rule: the format string is always a constant.

```c
snprintf(out, out_size, "event: %s", user_msg);
```

The compiler helps. The flags `-Wformat=2` (or `-Wformat -Wformat-security`) report a format string that is not a literal. Read these warnings in the build output of the starter code. Do not ignore them.

The test sends the text `%x %x %x %s` and checks that the output is the same text, with the prefix `event: `.

## 6. Unterminated strings

A C string ends with a zero byte. Many file and network formats store a text in a fixed-size field with no terminator. If you pass such a field to `strlen`, `strcpy`, or `printf("%s")`, the function reads past the end of the field. This is an out-of-bounds read (CWE-125). The weakness "improper null termination" has its own entry, CWE-170.

`strncpy` has the same trap. If the source is as long as the limit, the function copies all bytes and writes no terminator:

```c
strncpy(dst, (const char *)field, dst_size);
return (int)strlen(dst);
```

A safe copy has four steps:

1. Compute the maximum number of bytes to copy: the smaller of `field_len` and `dst_size - 1`.
2. Stop at the first zero byte inside that range (`memchr`).
3. Copy the bytes with `memcpy`.
4. Write the terminator yourself.

```c
size_t limit = field_len < dst_size - 1 ? field_len : dst_size - 1;
const unsigned char *nul = memchr(field, '\0', limit);
size_t n = nul != nullptr ? (size_t)(nul - field) : limit;
memcpy(dst, field, n);
dst[n] = '\0';
```

The test puts the field in a heap block that has exactly `field_len` bytes. Any read past the field is then a sanitizer report.

## 7. Sanitizers

A sanitizer is a compiler feature that adds checks to the program at build time. The checks run when the program runs. The GCC manual describes these options:

| Option | What it finds |
|---|---|
| `-fsanitize=address` (ASan) | Out-of-bounds access on heap, stack, and globals; use after free; use after scope |
| `-fsanitize=undefined` (UBSan) | Undefined behavior, for example signed overflow, bad shifts, null dereference, misaligned access |
| `-fsanitize=leak` (LSan) | Memory that is never freed. It is part of ASan on Linux. |
| `-fno-sanitize-recover=all` | Stops the program at the first report |

The test build in this module uses this command line:

```sh
cc -std=c23 -O1 -g -fsanitize=address,undefined -fno-sanitize-recover=all \
   -fno-omit-frame-pointer -Isrc -Itests tests/test_main.c src/safelib.c -o build/test_all
```

Rules for sanitizer use:

- Run all unit tests with the sanitizers on. This is the cheapest bug finder that you have.
- Use `-O1` and `-g`. The reports then show the line numbers, and the code is still fast.
- Do not ship a sanitizer build. ASan uses more memory and changes the memory layout.
- A sanitizer finds only the code paths that run. Add a fuzzer or more tests to reach more paths.
- ASan and a hardened build use different flags. Test both builds.

Each test in `tests/test_main.c` runs in a child process (`fork`). A sanitizer report ends the child with a non-zero exit code. The parent counts that test as failed and goes on. The last line of the output has the count.

## 8. Hardening flags

Hardening makes the use of an unfixed weakness harder. It does not replace a fix. The OpenSSF "Compiler Options Hardening Guide for C and C++" lists the recommended flags. This table has the flags that this module uses. Check each flag against your compiler version.

| Flag | Purpose |
|---|---|
| `-O2` | Needed for the fortify checks to work well |
| `-Wall -Wformat=2 -Wconversion` | Warnings for risky code, bad format strings, and unsafe conversions |
| `-U_FORTIFY_SOURCE -D_FORTIFY_SOURCE=3` | Run-time checks of buffer sizes in libc calls. `-U` clears a default of the distribution. |
| `-fstack-protector-strong` | A canary value that detects a stack overflow before a function returns |
| `-fstack-clash-protection` | Probes of large stack allocations |
| `-fcf-protection=full` | Intel CET (Control-flow Enforcement Technology) branch markers (`endbr64`) on x86-64 |
| `-fno-delete-null-pointer-checks` | Keeps null checks that the optimizer could remove |
| `-ftrivial-auto-var-init=zero` | Sets local variables without an initializer to zero |
| `-fPIE -pie` | A position-independent executable, so ASLR (address space layout randomization) can move it |
| `-Wl,-z,relro -Wl,-z,now` | Full RELRO: the relocation table becomes read-only after start |
| `-Wl,-z,noexecstack` | The stack is not executable |
| `-Wl,-z,nodlopen` | The binary cannot be loaded with `dlopen` |

The guide also lists `-fstrict-flex-arrays=3`, `-fno-strict-overflow`, `-fno-strict-aliasing`, `-Wtrampolines`, `-Wimplicit-fallthrough`, and `-mbranch-protection=standard` (AArch64). Add them when your code and your compiler need them.

The script `tools/check_hardening.sh` reads the finished binary:

| Check | Command in the script |
|---|---|
| PIE | `readelf -h`, type `DYN` |
| Full RELRO | `readelf -l` shows `GNU_RELRO`; `readelf -d` shows `BIND_NOW` |
| Non-executable stack | `readelf -lW`, the `GNU_STACK` header has no `E` flag |
| Stack protector | `readelf -sW` lists `__stack_chk_fail` |
| Fortify | `readelf -sW` lists `__snprintf_chk` or a related `_chk` symbol |
| CET | `objdump -d` shows `endbr64` instructions (x86-64 only) |

A hardening flag can have a cost. `-Wl,-z,now` makes the start a little slower. `-fstack-protector-strong` adds a small code size. Measure the cost for your program. In most cases the cost is small.

## 9. Memory-safe languages and bounds-safe interfaces

Defenses in C depend on the care of each developer. A memory-safe language moves most of the checks into the language. CISA and the NSA published the guide "Memory Safe Languages: Reducing Vulnerabilities in Modern Software Development" on 2025-06-24. The guide names the barriers to the change and gives ways to solve them. It also names language-level protections, library support, tooling, and training as the key measures.

How to use this in practice:

- Write new components in a memory-safe language when the project allows it. Examples are Rust, Go, Java, C#, Python, and Swift.
- Keep the C code that remains small and well tested. Run it under sanitizers.
- Put a narrow, checked interface between C and the safe language. Pass the pointer and the length together.
- Do not wait for a full rewrite. Replace the parts that parse data from outside first.

Bounds-safe interfaces help inside C. Examples from this module:

- A function takes a pointer and a size, and returns an error code (`copy_name`, `read_label`).
- A function that allocates checks the arithmetic (`ckd_mul`) and returns `nullptr` on error.
- Code uses `snprintf` with a size. Code does not use `sprintf`.
- Annex K of the C standard (`strcpy_s` and similar) is optional, and glibc does not implement it. Do not rely on it.
- A small `struct` that holds a pointer and a length (a "span" or "slice") makes the size travel with the pointer.

## 10. Standards map

| Item | Name | Where this module covers it |
|---|---|---|
| CWE-787 | Out-of-bounds Write | Section 2, Task 2 |
| CWE-120 / CWE-121 / CWE-122 | Buffer copy without a size check; stack and heap overflow | Section 2, Task 2 |
| CWE-125 | Out-of-bounds Read | Section 6, Task 5 |
| CWE-416 | Use After Free | Section 3, Task 1 |
| CWE-190 / CWE-680 | Integer overflow and the chain to a buffer overflow | Section 4, Task 3 |
| CWE-134 | Use of Externally-Controlled Format String | Section 5, Task 4 |
| CWE-170 | Improper Null Termination | Section 6, Task 5 |
| CWE-476 | NULL Pointer Dereference | Argument checks in all functions; UBSan |
| OpenSSF Compiler Options Hardening Guide | Compiler and linker flags | Section 8, Task 6 |
| CISA / NSA memory-safe languages guide (2025-06-24) | Move to memory-safe languages | Section 9 |
| SEI CERT C rules ARR30-C, MEM30-C, INT30-C, FIO30-C, STR32-C | Matching secure-coding rules (named, not read for this module) | Sections 2 to 6 |

## Project tasks

Work in `project/`. Run `make test` after each task. The file `src/safelib.c` has the `TODO(n)` marks.

1. **TODO(1), `list_pop`.** Read the value of the node before you free it. The test `list_pop_reads_before_free` fails under ASan until you fix it.
2. **TODO(2), `copy_name`.** Reject a name that does not fit with its terminator. On error, leave `dst` as an empty string. Use `strnlen` and `memcpy`.
3. **TODO(3), `table_new`.** Check `count * elem_size` with `ckd_mul`. Reject zero sizes. Return `nullptr` on error. Do not leak `t` on an error path.
4. **TODO(4), `log_format`.** Use one `snprintf` call with the constant format `"event: %s"`. Return `-1` when the output does not fit.
5. **TODO(5), `read_label`.** Copy at most `dst_size - 1` bytes. Stop at an embedded zero byte. Always write the terminator. Return the number of bytes that you stored.
6. **TODO(6), `Makefile`.** Set `HARDEN` to the flags of section 8. Then run `make check-hardening` until every line says `ok`.

Hints:

- Read the ASan report from the top. The first stack trace shows the line of the bad access.
- A `FAIL` line in the test output shows the test name. Read the test in `tests/test_main.c`.
- Build with `-Wformat=2`. The starter code prints a warning for Task 4.

## Run the tests

```sh
cd solution
make test
```

The solution prints 17 `PASS` lines for the function tests, one `PASS hardened_binary` line, and this last line:

```text
18 passed, 0 failed
```

The starter code in `project/` prints a line with `failed` greater than 0 and exits with a non-zero code. The test `hardened_binary` runs `tools/check_hardening.sh` on `build/memtool_hardened`.

## Common mistakes

- You fix the symptom, not the cause. For example, you make the buffer larger. Then a longer input breaks the code again. Check the length instead.
- You test only with input that fits. Add a test for the exact limit and for one byte more.
- You run the tests without the sanitizers. A bug can stay hidden for years.
- You use `strncpy` as a "safe" `strcpy`. It does not write a terminator when the source is long.
- You add `-D_FORTIFY_SOURCE=3` and build at `-O0`. The checks need optimization.
- You treat hardening flags as a fix. A flag only reduces the risk. The weakness stays in the code.

## Going further

- Add a test that frees the table twice in a row. Make `table_free` safe for this use.
- Write a small libFuzzer or AFL++ harness for `read_label`. This module does not include a fuzzer.
- Replace `table_new` with a version that uses a flexible array member and `-fstrict-flex-arrays=3`.
- Write the same `read_label` in Rust and call it from C through a narrow interface.

## Verification status

Checked on 2026-12-16 with gcc 14.2 and `-std=c23`. The sanitizer libraries link and run on this machine.

- `make test` in `solution/`: `18 passed, 0 failed`.
- `make test` in `project/`: `5 passed, 13 failed` (the starter code fails on purpose; `make` then reports an error).
- The files in `tests/` and `tools/` are the same in `project/` and `solution/`.
- `make test` in `solution/` with gcc 15.3.0 (Docker `gcc:15`, no network): `18 passed, 0 failed`.
- Not checked: `clang` (not present on this machine). The `Makefile` accepts `CC=clang`.
- Not checked: CET markers on an AArch64 machine. The script skips that check there.

## Sources

- https://cwe.mitre.org/top25/archive/2025/2025_top25_list.html - ranks and names of CWE-787, CWE-416, CWE-125, CWE-120, CWE-476, CWE-121, CWE-122 in the 2025 list (checked 2026-12-16). The page https://cwe.mitre.org/top25/index.html names a "2026" list, but this module could not read the ranked 2026 entries. Not confirmed: the 2026 ranks.
- https://cwe.mitre.org/data/definitions/190.html - CWE-190 name and the link to CWE-680 (checked 2026-12-16).
- https://cwe.mitre.org/data/definitions/134.html and https://cwe.mitre.org/data/definitions/170.html - names of CWE-134 and CWE-170 (not confirmed: the pages were not read for this module).
- https://best.openssf.org/Compiler-Hardening-Guides/Compiler-Options-Hardening-Guide-for-C-and-C++.html - the hardening flags and their purpose in section 8 (checked 2026-12-16; the first 100000 characters of the page were read).
- https://www.cisa.gov/resources-tools/resources/memory-safe-languages-reducing-vulnerabilities-modern-software-development - the CISA and NSA guide, published 2025-06-24, and its key measures (checked 2026-12-16).
- https://gcc.gnu.org/onlinedocs/gcc/Instrumentation-Options.html - what `-fsanitize=address`, `-fsanitize=undefined`, `-fsanitize=leak`, and `-fno-sanitize-recover` do (checked 2026-12-16).
- https://cmu-sei.github.io/secure-coding-standards/sei-cert-c-coding-standard/rules/ - SEI CERT C rule identifiers named in the standards map (not confirmed: rule pages were not read for this module).

Content without a source is the author's own design.
