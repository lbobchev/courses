# Secure Coding in C: CERT C, MISRA, Memory Safety, and Hardening

> **Level:** Advanced · **Time:** 6-8 hours · **Tested with:** ISO C23; gcc 14.2 and clang 19.1.7; glibc 2.41; AddressSanitizer and UBSan

## What you will build

You get a small request parser. It has eight planted security bugs, one in each function. Attack tests send hostile input to each function. You audit the code, fix each bug, and run the tests under AddressSanitizer (ASan) and UBSan until all tests pass.

You also build the program with hardening flags. Then you check the result with a script. A demo shows why a `memset` of a secret can disappear.

## What you will learn

- Recognize the main classes of memory-safety and input-handling bugs in C, and name the matching CERT C rule.
- Validate lengths, counts, and sizes before use, with overflow-safe arithmetic.
- Treat all external data as hostile, and parse it with bounds checks.
- Free and replace memory in the right order, and wipe secrets so that the compiler cannot remove the wipe.
- Choose and verify compiler and linker hardening flags.
- Describe what MISRA C is, and how it differs from CERT C.

## Before you start

Prerequisites (skills):

- You can write C with pointers, arrays, `malloc`, and `free`.
- You can read a hexadecimal dump and a big-endian number.
- You know what a buffer overflow is, at a basic level.
- You can read a `Makefile` with the targets `all`, `test`, `asan`, and `clean`.

Setup:

1. Install the tools. You need `gcc` 14 or `clang` 19, `make`, `readelf`, and `objdump`.
2. Run these commands in the `solution` folder or the `project` folder.

```sh
cd solution          # or: cd project
make test            # AddressSanitizer + UBSan build, runs the 8 attack tests
make check-hardening # builds with hardening flags and checks the binary
make clean
cd ../demo
make show           # shows that gcc -O2 removes a dead memset
```

3. To use another compiler, run `make test CC=clang`.

## 1. The threat model

Secure code assumes that data from outside is hostile. "Outside" means the network, files, the command line, environment variables, other processes, hardware, and even other parts of the program that you do not control.

A **vulnerability** is a bug that an attacker can use. In C, most serious vulnerabilities come from memory errors. Examples are a write or a read outside an object, a use of freed memory, and an integer that wraps and then sizes a buffer. The effects range from a crash (a denial of service), to a leak of secrets, to running attacker code.

Defense has layers:

1. **Write code that is correct by construction.** Check every size and every index. This module covers this layer.
2. **Find the bugs.** Use warnings, static analysis, sanitizers, fuzzing, and code review.
3. **Reduce the damage.** Use hardening flags, least privilege, and sandboxing.

No layer is enough alone.

## 2. SEI CERT C: what it is

The SEI CERT C Coding Standard is a set of rules and recommendations. They avoid unsafe, undefined, and unspecified behavior in C. It is a public wiki. It is also hosted at https://cmu-sei.github.io/secure-coding-standards/sei-cert-c-coding-standard/rules/. The old address https://wiki.sei.cmu.edu/confluence/display/c redirects to that page (checked). The standard groups the rules by area. Each area has a three-letter prefix: PRE (preprocessor), DCL (declarations), EXP (expressions), INT (integers), FLP (floating point), ARR (arrays), STR (strings), MEM (memory), FIO (input and output), ENV (environment), SIG (signals), ERR (error handling), API, CON (concurrency), MSC (miscellaneous), POS (POSIX), and WIN (Windows). The rule list page shows these 17 prefixes. Checked.

Terms:

- **Rule**: you must follow it. A violation is a likely defect.
- **Recommendation**: a good practice. Its IDs look like `MSC06-C` or `FIO01-C`.
- Each page gives a title, a non-compliant example, a compliant solution, a risk assessment, and related guidelines.

Rule titles that were checked (from the rule list page):

| ID | Title |
|---|---|
| ARR30-C | Do not form or use out-of-bounds pointers or array subscripts |
| ARR38-C | Guarantee that library functions do not form invalid pointers |
| INT30-C | Ensure that unsigned integer operations do not wrap |
| INT31-C | Ensure that integer conversions do not result in lost or misinterpreted data |
| INT32-C | Ensure that operations on signed integers do not result in overflow |
| INT33-C | Ensure that division and remainder operations do not result in divide-by-zero errors |
| MEM30-C | Do not access freed memory |
| MEM31-C | Free dynamically allocated memory when no longer needed |
| MEM34-C | Only free memory allocated dynamically |
| MEM35-C | Allocate sufficient memory for an object |
| FIO30-C | Exclude user input from format strings |
| FIO34-C | Distinguish between characters read from a file and EOF or WEOF |
| STR31-C | Guarantee that storage for strings has sufficient space for character data and the null terminator |
| STR32-C | Do not pass a non-null-terminated character sequence to a library function that expects a string |
| EXP33-C | Do not read uninitialized memory |
| EXP34-C | Do not dereference null pointers |
| ENV33-C | Do not call `system()` |
| CON33-C | Avoid race conditions when using library functions |
| SIG30-C | Call only asynchronous-safe functions within signal handlers |

The titles are copied from the checked page. The text of the pages is not reproduced here. Read each rule on the site.

## 3. The eight bugs and their rules

Each task in this module maps to one rule family:

| Task | Function | Bug | CERT C rule |
|---|---|---|---|
| 1 | `parse_header` | reads 8 bytes with no length check | ARR30-C, ARR38-C |
| 2 | `copy_field` | copy is larger than the destination | STR31-C, ARR38-C |
| 3 | `records_new` | 32-bit product wraps, so the allocation is too small | INT30-C, MEM35-C |
| 4 | `read_prefixed` | signed length turns negative and passes the checks | INT31-C, ARR38-C |
| 5 | `log_line` | user text is used as a format string | FIO30-C |
| 6 | `session_rotate` | read after free | MEM30-C |
| 7 | `path_is_safe` | rejects only a leading `../` | related: FIO02-C (canonicalize path names. Named, not checked here.) |
| 8 | `secure_zero` | a wipe that the compiler can remove | MSC06-C (named, not checked here) |

## 4. Task 1: validate the length before you read (ARR30-C, ARR38-C)

```c
int parse_header(const uint8_t *buf, size_t len, header *h)
{
    if (buf == nullptr || h == nullptr || len < HEADER_SIZE || buf[0] != 1) {
        return -1;
    }
    h->version = buf[0];
    h->flags = buf[1];
    h->body_len = (uint16_t)((buf[2] << 8) | buf[3]);
    h->request_id = (uint32_t)buf[4] << 24 | (uint32_t)buf[5] << 16 |
                    (uint32_t)buf[6] << 8 | buf[7];
    return 0;
}
```

Rules:

- A packet is only as long as `len` says. Check `len` against the **fixed part** before you read it. Check each declared length against the data before you read the variable part.
- Order the checks: null pointers first, then lengths, then values.
- Parse wire formats with bytes and shifts. The format is big endian. Do not cast the buffer to a `struct`. A cast has alignment, aliasing, padding, and byte-order problems.
- Promote before you shift. In `buf[4] << 24`, the shift is an `int` shift into the sign bit. Cast to `uint32_t` first.
- Check that you changed no output on failure, or document the behavior.
- The attack test uses a heap buffer with the **exact** length. So AddressSanitizer reports any read past the end.

## 5. Task 2: bounded copy (STR31-C)

```c
int copy_field(char *dst, size_t cap, const uint8_t *src, size_t n)
{
    if (dst == nullptr || src == nullptr || cap == 0 || n >= cap) {
        return -1;
    }
    memcpy(dst, src, n);
    dst[n] = '\0';
    return 0;
}
```

- The terminator needs one byte. So the test is `n >= cap`, not `n > cap`.
- The size of the **destination** decides, not the size of the source.
- A length from the input (`n`) is untrusted. It can be `SIZE_MAX`.
- Prefer `snprintf`, `memcpy` after a check, and `memccpy`. Do not use `strcpy`, `strcat`, `sprintf`, `gets`, or `strncpy`.
- Return an error when the text is truncated. Silent truncation can change the meaning of a path, a name, or a command.

## 6. Task 3: overflow in size computations (INT30-C, MEM35-C)

```c
void *records_new(uint32_t count, uint32_t rec_size)
{
    size_t total;
    if (count == 0 || rec_size == 0 || ckd_mul(&total, (size_t)count, (size_t)rec_size) ||
        total > RECORDS_MAX_BYTES) {
        return nullptr;
    }
    return calloc(count, rec_size);
}
```

- A product of `count * rec_size` in 32 bits wraps. For example, `65537 * 65537` is `131073` after the wrap. The program then allocates 128 KiB, and later it writes 4 GiB. This is a heap overflow.
- `ckd_mul` from `<stdckdint.h>` (C23) reports an overflow. Use it for every size that comes from outside.
- `calloc(count, size)` checks the product itself, and it zeroes the memory. Prefer `calloc` for arrays.
- Set an **upper limit** for sizes that come from outside (`RECORDS_MAX_BYTES`). A limit also stops a "small request, huge allocation" denial of service.
- On a 64-bit system, a product of two 32-bit values fits in 64 bits. Do not rely on that on 32-bit systems. Do not rely on it for three factors.
- The same rule applies to `realloc(p, n * size)` and to `malloc(sizeof *p + n)`.

Allocation patterns:

```c
T *p = calloc(n, sizeof *p);          /* sizeof *p follows the type of p */
if (p == nullptr) {
    return ERR_NOMEM;
}

T *grown = realloc(p, new_bytes);     /* never p = realloc(p, ...) */
if (grown == nullptr) {
    free(p);
    return ERR_NOMEM;
}
p = grown;
```

- Use `sizeof *p`, not `sizeof(T)`. The size then follows the pointer type.
- Check every allocation result.
- Free on every error path. One `goto cleanup` label for each function keeps this simple.
- Set a pointer to `nullptr` after `free`, when the pointer stays in scope.
- Never call `free` on a pointer that did not come from `malloc` or one of its relatives (MEM34-C).

## 7. Task 4: signed and unsigned lengths (INT31-C)

```c
int read_prefixed(const uint8_t *buf, size_t len, uint8_t *out, size_t out_cap, size_t *out_len)
{
    if (buf == nullptr || out == nullptr || out_len == nullptr || len < 2) {
        return -1;
    }
    size_t n = (size_t)((buf[0] << 8) | buf[1]);
    if (n > out_cap || n > len - 2) {
        return -1;
    }
    memcpy(out, buf + 2, n);
    *out_len = n;
    return 0;
}
```

The bug: a length that is read as `int16_t` is `-1` for `FF FF`. The test `n > out_cap` is false for a negative number. The test `2 + n > len` is also false. So `memcpy(out, buf + 2, (size_t)n)` copies 2^64 - 1 bytes.

Rules:

- Lengths and counts are **unsigned** (`size_t`). Read them as unsigned values.
- Write the bounds test in a form that cannot wrap. After you know that `len >= 2`, write `n > len - 2`. Do not write `2 + n > len`.
- `-Wsign-compare` and `-Wsign-conversion` warn about many of these cases. Read these warnings.
- Test with the edge values: 0, 1, the limit, the limit plus 1, `0x7FFF`, `0x8000`, and `0xFFFF`.

## 8. Task 5: format strings (FIO30-C)

```c
snprintf(out, cap, "log: %s", user);        /* the user text is an argument */
```

The bug is `snprintf(out, cap, user)`. If `user` contains `%x` or `%s`, `printf` reads values from the stack. The conversion `%n` **writes** the number of characters to a pointer that comes from the stack. Attackers use this to leak data and to write memory.

Rules:

- The format argument is always a string literal, or a string that your code builds from literals. It is never user data.
- Use `"%s"` to print a string: `printf("%s", text)` or `fputs(text, stdout)`.
- Compile with `-Wformat -Wformat-security` (also `-Wformat=2`). gcc and clang warn when the format is not a literal and there are no arguments. The starter code in `project/` does not warn with `-Wall -Wextra -Wpedantic` alone on this machine. So turn the warning on. It is part of the hardening list below.
- If you wrap `printf`, mark your function with `[[gnu::format(printf, 2, 3)]]`. Then the compiler checks the callers.
- Check the return value of `snprintf`. It is the length that **would** have been written. A value that is `>= cap` means truncation.

## 9. Task 6: use after free (MEM30-C)

```c
int session_rotate(session *s, char suffix)
{
    char *fresh = malloc(s->token_len + 2);
    if (fresh == nullptr) {
        return -1;
    }
    memcpy(fresh, s->token, s->token_len);     /* use the old data first */
    fresh[s->token_len] = suffix;
    fresh[s->token_len + 1] = '\0';
    free(s->token);                             /* free it last */
    s->token = fresh;
    s->token_len++;
    return 0;
}
```

- The bug moved `free(s->token)` before the `memcpy`. The memory block can be reused at once. So the copy reads garbage, or data that the attacker controls.
- The rule is **copy, then free**. Build the new state completely. Then swap it in. Then free the old state.
- Set freed pointers to `nullptr`.
- Related bugs are a double free, a free of a pointer that points inside a block, a return of a pointer to a local object, and a kept pointer into a buffer that `realloc` moved.
- AddressSanitizer reports `heap-use-after-free`. The report shows the stack of the allocation, of the free, and of the use.

## 10. Task 7: path validation (CERT FIO02-C, related)

```c
bool path_is_safe(const char *path)
{
    if (path == nullptr || path[0] == '\0' || path[0] == '/') {
        return false;
    }
    const char *p = path;
    while (*p != '\0') {
        const char *end = p;
        while (*end != '\0' && *end != '/') {
            if (*end == '\\' || (unsigned char)*end < 0x20) {
                return false;
            }
            end++;
        }
        if (end - p == 2 && p[0] == '.' && p[1] == '.') {
            return false;
        }
        p = *end == '/' ? end + 1 : end;
    }
    return true;
}
```

- A **path traversal** attack puts `..` in a path to leave the allowed directory. An example is `uploads/../../etc/passwd`.
- The check must look at each **component**, which is the text between two `/` characters. `..hidden` and `a..b` are allowed. `..` is not.
- Reject absolute paths, backslashes (the Windows separator), and control characters.
- A text check alone is not enough. Symbolic links and races (TOCTOU: time of check to time of use) can still leave the allowed directory. Open the file relative to a directory handle. Use `openat` with `O_NOFOLLOW`, or `openat2` with `RESOLVE_BENEATH` on Linux. Then check the result. NOT run in this module.
- Do not call `system()`, and do not build shell commands from user text (ENV33-C). Pass the arguments to the `execve` family of functions, without a shell.

## 11. Task 8: wiping secrets (MSC06-C)

A compiler can remove a write to an object that is never read again. This is legal "dead store elimination". A `memset` of a key buffer right before the function ends is such a write.

The file `demo/dead_store.c` has two functions. Run `make show` in `demo/`:

```text
stores of zero bytes in with_memset:
0
stores of zero bytes in with_volatile_wipe:
2
```

With gcc 14.2 at `-O2`, the `memset` is **removed**. The assembly of `with_memset` stores the secret and calls `use`, and it never clears the array. The volatile loop keeps its stores. Observed.

Ways to wipe a secret:

| Method | Notes |
|---|---|
| `memset_explicit(p, 0, n)` | C23, `<string.h>`. The standard says that the call is not optimized away. gcc 14.2 with glibc 2.41 on this machine does **not** declare it (an implicit declaration error). Observed. |
| `explicit_bzero(p, n)` | BSD, glibc 2.25 and newer. Not in ISO C. |
| `memset_s` | Annex K, optional, not in glibc |
| A loop through a `volatile unsigned char *` | portable and slow. Works on any compiler. |
| `SecureZeroMemory` | Windows |

This module probes for `memset_explicit` in the `Makefile`, with a test compile. If the probe works, the `Makefile` defines `HAVE_MEMSET_EXPLICIT`. On this machine, the probe fails. So the volatile loop is used.

```c
void secure_zero(void *p, size_t n)
{
#ifdef HAVE_MEMSET_EXPLICIT
    memset_explicit(p, 0, n);
#else
    volatile unsigned char *v = p;
    while (n-- > 0) {
        *v++ = 0;
    }
#endif
}
```

Other points about secrets:

- Wipe the secret on **every** path, including the error paths. A `cleanup` label helps.
- A wipe does not remove copies in registers, in spilled stack slots, in caches, in swap, or in core dumps. For key material, lock the memory with `mlock`, and disable core dumps if needed. NOT run.
- Compare secrets with a **constant-time** function, not with `memcmp`. `memcmp` returns at the first difference, and the time that it takes leaks information.
- Do not log secrets. Do not put them in command-line arguments, which other users can see in `ps`. Do not put them in environment variables when you can avoid that.

## 12. Other common vulnerability classes

- **Null dereference** (EXP34-C): check the result of `malloc`, `fopen`, and `strchr`. On some systems, the zero page can be mapped.
- **Uninitialized memory** (EXP33-C): reading an uninitialized variable or a padding byte leaks stack or heap content. Initialize with `= {}` (C23) or with `calloc`. Zero the structs before you copy them to a client, because padding bytes can hold old data.
- **Division by zero** (INT33-C) and `INT_MIN / -1`.
- **Off-by-one errors**: a `<=` in a loop over an array, and a forgotten terminator.
- **Signed overflow**: this is UB. The compiler can delete your overflow check. See the undefined-behavior topics of this course.
- **Race conditions** (TOCTOU): `if (access(path, W_OK) == 0) open(path, ...)` has a gap. Open the file first, then check it with `fstat` on the descriptor.
- **Unsafe functions**: `gets` (removed), `strcpy`, `strcat`, `sprintf`, `scanf("%s")` without a width, `strtok` (it has hidden state), `tmpnam` (a race), and `rand()` for secrets. For secrets, use the system random source, such as `getrandom`.
- **Integer to pointer and back**, and pointer arithmetic with scaled integers (ARR39-C).
- **Signal handlers** (SIG30-C): call only async-signal-safe functions.
- **Library functions that take sizes in different units**: bytes, elements, or characters.
- **Environment and current directory**: do not trust `PATH`, `LD_LIBRARY_PATH`, or the working directory in privileged programs.

## 13. A strategy for memory safety in a C code base

C cannot check bounds. A code base must add the checks itself. A practical strategy has these steps:

1. **Carry sizes with pointers.** Use `(pointer, length)` pairs, a `struct` with both values, or the views from the strings topic of this course. A function that takes `char *` and no size cannot be made safe.
2. **Centralize parsing.** One small, well-tested, fuzzed library parses each external format. The rest of the code receives validated structures.
3. **Validate early, and validate once.** Check the data at the border. Keep the checked data in a typed form.
4. **Wrap allocation.** Use helper functions that check overflow and zero the memory (the `xcalloc` style). Make leaks and double frees rare, with clear ownership. See the API-design topics of this course.
5. **Ban the unsafe functions** in the style guide and in the linter. `clang-tidy` has a check for insecure API use, with caveats. See the build-and-tooling topics of this course.
6. **Always build the tests with warnings and sanitizers** (ASan and UBSan). Fuzz all parsers.
7. **Enable hardening flags** in release builds (section 15).
8. **Reduce the attack surface.** Drop privileges after start. Run in a sandbox (seccomp or namespaces). Split risky parsing into a low-privilege process.
9. **Move the riskiest parts** to a memory-safe language, one component at a time, when the cost is acceptable. This is a design decision for your team, not a rule.

## 14. `-fbounds-safety` (clang): status

`-fbounds-safety` is a proposed C extension for clang. It turns out-of-bounds accesses into deterministic traps. Annotations such as `__counted_by(n)` tell the compiler how many elements a pointer covers.

Status from the checked documentation page (https://clang.llvm.org/docs/BoundsSafety/index.html):

- The feature is still being added to upstream clang step by step. The page says that it is "not yet available to users" in mainline clang.
- Until the model is complete, the feature is guarded by the experimental `-cc1` flag `-fexperimental-bounds-safety`.
- `__counted_by` and `__sized_by` (and their `_or_null` variants) are available on struct fields, with limits. The count must be a single identifier. They are used by `-fsanitize=array-bounds` and by `_FORTIFY_SOURCE=3`.
- Other annotations (`__single`, `__ended_by`, `__null_terminated`, and `__unsafe_indexable`) are planned. They are not yet available.
- The full model exists in the `swiftlang/llvm-project` fork (stable/21.x).
- The project aims to make the annotations ready for open-source use by early 2027.

Practical advice: do not depend on this feature in a portable code base. You can add `__counted_by` annotations behind a macro that expands to nothing on other compilers. Then the code is ready. Not run on this machine, because clang 19.1.7 has no support. NOT RUN.

## 15. Hardening flags

Hardening flags make exploitation harder. They do not remove bugs. Use them in release builds, together with sanitizers in the tests. The flags below are for gcc and clang on Linux. Check your compiler documentation for each flag.

| Flag | Effect |
|---|---|
| `-D_FORTIFY_SOURCE=3` (needs `-O1` or higher) | checked versions of `memcpy`, `strcpy`, `snprintf`, and others, when the object size is known. Level 3 also uses dynamic sizes (gcc 12 and newer, glibc 2.33 and newer). |
| `-fstack-protector-strong` | stack canary in functions with arrays or address-taken locals |
| `-fstack-clash-protection` | probes stack pages in large frames |
| `-fcf-protection=full` | control-flow integrity for x86 (`endbr64`, shadow stack) |
| `-fPIE -pie` | position-independent executable, so address layout randomization (ASLR) covers the program |
| `-Wl,-z,relro,-z,now` | full RELRO. The dynamic linker resolves symbols at start, and it makes the GOT read-only. |
| `-Wl,-z,noexecstack` | the stack is not executable |
| `-ftrivial-auto-var-init=zero` | zero-fills automatic variables (gcc 12, clang 8) |
| `-fno-delete-null-pointer-checks` | keeps null checks after dereferences |
| `-fwrapv`, `-fno-strict-aliasing` | defined overflow, and no type-based alias analysis. Use these only for old code. |
| `-Wformat=2 -Wformat-security` | warn on risky format strings |
| `-Wall -Wextra -Wconversion -Wsign-conversion -Wshadow` | warn on integer and sign issues |
| `-fsanitize=undefined -fsanitize-trap=undefined` | UBSan that traps. It is small enough for production in some projects. Check support for clang and gcc. |

The `check-hardening` target builds the solution with these flags:

```sh
cc -std=c23 -O2 -D_FORTIFY_SOURCE=3 -fstack-protector-strong -fstack-clash-protection \
   -fcf-protection=full -fPIE -pie -Wl,-z,relro,-z,now -Wl,-z,noexecstack \
   src/main.c src/request.c src/secure.c -o build/reqtool_hardened
```

The script `tools/check_hardening.sh` then checks the binary with `readelf` and `objdump`:

| Check | Command | Result here |
|---|---|---|
| PIE | `readelf -h` shows type `DYN` | ok |
| RELRO | `readelf -l` shows `GNU_RELRO` | ok |
| BIND_NOW | `readelf -d` shows `BIND_NOW` | ok |
| non-executable stack | `GNU_STACK` is not `RWE` | ok |
| stack protector | `readelf -s` has `__stack_chk_fail` | ok |
| fortify | `readelf -s` has `_chk` symbols | ok |
| CET | `objdump -d` has `endbr64` | ok |

All seven checks passed with gcc 14.2.0. Observed. The check for the CET property note (`readelf -n`) found no note in this binary on this machine. So the script checks the `endbr64` instructions instead. Observed.

Hardening does not replace correct code. Each flag has a small cost, and each flag has gaps. Test the release build, not only the test build.

## 16. MISRA C: what it is

MISRA C is a set of coding guidelines for C. Safety-critical industries use it, for example automotive, rail, aerospace, and medical. The MISRA consortium publishes it. The first edition was published in 1998. The current edition on the MISRA site is MISRA C:2025, published in March 2025. It is an incremental update of the 2012 series, and it keeps support for C11, C18, and earlier standards. Source: https://www.misra.org.uk/misra-c/ (checked). The page does not state the number of guidelines or the C23 coverage. Do not claim either without reading the document.

These facts about MISRA C are common knowledge. This module did NOT check them on the page:

- The guidelines are split into **directives** (they need human judgment) and **rules** (a tool can check them).
- Each guideline has a category: mandatory, required, or advisory.
- A project states which guidelines it follows. It records each **deviation**, with a reason.
- MISRA sells the document. This module does not reproduce the rule text.

How MISRA C differs from CERT C:

| | CERT C | MISRA C |
|---|---|---|
| Aim | security (and reliability) | safety and reliability |
| Cost | free, public | the document is sold |
| Style | rules with examples and risk ranking | numbered guidelines with categories and a deviation process |
| Typical use | web, systems, open source | embedded, certified products |

Both standards tell you to avoid undefined behavior, to check inputs, and to keep the language subset small. Tools such as `cppcheck` (a MISRA addon needs the rule texts from the licensee), `clang-tidy` (the `cert-*` checks), and commercial analyzers check parts of these standards. NOT run here.

## 17. Review checklist for C security

For each function that handles external data, check these points:

1. Which inputs come from outside? Where is each length checked?
2. Can any arithmetic on sizes wrap or become negative?
3. Is every allocation checked, and is every path freed?
4. Is each pointer valid at each use? It must not be null, freed, or out of range.
5. Is every string terminated, and is its space big enough?
6. Is there any format string or command that comes from user data?
7. Are secrets wiped, compared in constant time, and kept out of logs?
8. Is there a test with an attack input, and a fuzz target?

## Coming from another language

- Java, Python, Go, Rust (safe code): bounds checks, null checks, and garbage collection or ownership rules are built in. In C, you write each check.
- JavaScript: the language has no memory errors. In C, the same bug classes cause most security advisories.
- All: hardening in C is a second line of defense. The first line is a check on every length.

## Project tasks

Work in `project/src/request.c` and `project/src/secure.c`. Each function that you must audit has a `TODO(n)` comment. The tests send attack inputs. AddressSanitizer and UBSan stop the program at the first memory error or UB. The harness runs each test in its own process.

1. **parse_header**. Goal: reject short input, null pointers, and a bad version. Parse the fields as big endian. Hint: compare `len` with `HEADER_SIZE` before any read. Test: lengths 1 to 7 on an exact-size heap buffer, `nullptr`, and version 2.
2. **copy_field**. Goal: copy only when the text and its terminator fit. Otherwise, return `-1`. Hint: `n >= cap`. Test: `n` of 7, 0, 8, 26, and `SIZE_MAX`; `cap == 0`; null pointers.
3. **records_new**. Goal: reject zero, overflow, and sizes above `RECORDS_MAX_BYTES`. Return zeroed memory. Hint: `ckd_mul` on `size_t` values, then `calloc`. Test: `65537 x 65537` (it wraps to 131073 in 32 bits), and the 16 MiB edge.
4. **read_prefixed**. Goal: an unsigned 16-bit length, checked against `out_cap` and against the rest of the input. Hint: `n > len - 2`. Test: `FF FF`, `80 00`, a length of 9 for a buffer of 8, a cut message, and a one-byte input.
5. **log_line**. Goal: `"log: "` followed by the user text, with the text treated as data. Hint: use the literal format `"log: %s"`. Test: texts with `%d`, `%s`, `%n`, and `%x`. Truncation gives `-1`, and the result is still a terminated string.
6. **session_rotate**. Goal: copy first, then free. Hint: free the old token last. Test: two rotations. ASan reports a use after free if you free early.
7. **path_is_safe**. Goal: check each path component. Test: 7 safe paths and 12 unsafe paths, including `a/../../x`, `x/./../y`, and `a//..//b`.
8. **secure_zero**. Goal: a wipe that the compiler cannot remove. Hint: `memset_explicit` or a volatile loop. Test: all bytes zero, a range inside a buffer, and `secure_zero(nullptr, 0)`. Then run `make show` in `demo/` to see why `memset` is not enough.

## Run the tests

```sh
cd solution && make test
```

Expected result for `solution/`: `8 passed, 0 failed`. For `project/` at the start: `0 passed, 8 failed`, with AddressSanitizer and UBSan reports. Then run `make check-hardening`. It prints seven `ok` lines.

## Common mistakes

- You check `n > cap`, where `n >= cap` is needed, and you lose the byte for the terminator.
- You read a length as a signed type.
- You check a length after you have used it.
- You write the overflow check as `a * b > max`. The product has already wrapped.
- You free before you copy.
- You pass user text as the format of `printf`.
- You check only the first component of a path.
- You use `memset` to clear a key, and you trust the result.
- You switch on hardening flags, and then you stop testing for bugs.

## Going further

- Write a fuzz target for `parse_header` and `read_prefixed` (see the testing topics of this course). Run it with ASan.
- Add `[[gnu::format(printf, 3, 4)]]` to a wrapper, and read the warning on a wrong call.
- Open files with `openat`, relative to a base directory, and with `O_NOFOLLOW`. Test with a symbolic link that points outside.
- Compile with `-ftrivial-auto-var-init=zero`, and compare the size and speed of the test binary.

## Verification status

- `make test` in `solution/` with gcc 14.2.0 (ASan and UBSan, `-O1`): `8 passed, 0 failed`, no warnings. PASSED.
- `make test CC=clang` in `solution/` with clang 19.1.7: `8 passed, 0 failed`. PASSED.
- `make asan` in `solution/` with gcc 14.2.0: `8 passed, 0 failed`. PASSED.
- `make test` in `project/` with gcc 14.2.0: `0 passed, 8 failed`. ASan and UBSan reports for the buggy functions. As expected.
- `make check-hardening` in `solution/` with gcc 14.2.0: seven `ok` lines. PASSED.
- `make show` in `demo/` with gcc 14.2.0 at `-O2`: `with_memset` has 0 zero stores, and `with_volatile_wipe` has 2. PASSED (it shows the effect).
- `memset_explicit`: not declared by glibc 2.41 with gcc 14.2.0 and `-std=c23`. The probe in the `Makefile` fell back to the volatile loop. Observed. The code path with `memset_explicit` is NOT RUN.
- `build/reqtool` run with an 11-byte request printed `log: id=7 name=abc`. PASSED.
- NOT RUN: `-fbounds-safety` (not in clang 19.1.7), `-fsanitize-trap`, `openat2`, MISRA tools, MSan, `-ftrivial-auto-var-init`, and the hardened build with another libc.

## Sources

- https://cmu-sei.github.io/secure-coding-standards/sei-cert-c-coding-standard/rules/ (checked: rule IDs and titles in section 2, the 17 prefixes, and the old wiki address that redirects here.)
- https://wiki.sei.cmu.edu/confluence/display/c (named as the old address. It returned a 301 redirect to the page above.)
- https://clang.llvm.org/docs/BoundsSafety/index.html (checked: status, the flag `-fexperimental-bounds-safety`, annotations, fork, and timeline.)
- https://www.misra.org.uk/misra-c/ (checked: first published 1998, MISRA C:2025 published March 2025, support for C11 and C18. The number of guidelines and the C23 coverage are not stated.)
- https://gcc.gnu.org/projects/c-status.html and https://clang.llvm.org/c_status.html (checked in another part of this course for `<stdckdint.h>`. `memset_explicit` is not listed on either page.)
- https://en.cppreference.com/w/c/string/byte/memset (named for `memset_explicit` and `memset_s`. NOT fetched.)
- https://gcc.gnu.org/onlinedocs/gcc/Instrumentation-Options.html and https://gcc.gnu.org/onlinedocs/gcc/Optimize-Options.html (named for the hardening flags. NOT fetched. The flags were run, and the result was checked with `readelf`.)
- CERT recommendations MSC06-C and FIO02-C: named from memory. The titles were NOT checked.
- Content without a source is the author's own design. This includes the eight bugs, the tests, and the hardening script.
