# Strings, Buffers and Format Strings in C

> **Level:** Beginner · **Time:** 6-8 hours · **Tested with:** ISO C23; GCC 14.2.0, Clang 19.1.7, glibc 2.41

## Before you start

- You can write C functions that take pointers and sizes, and you can compile with `gcc -std=c23 -Wall -Wextra -Wpedantic`.
- You can explain what an array and a pointer to its first element are.
- Recap: a C string is an array of `char` with a zero byte (`'\0'`) at the end. A `char *` that points into it is how you pass it around. The length of the array is not stored. `strlen(s)` counts the bytes before the first zero byte. The array needs `strlen(s) + 1` bytes.


## What you will build
You build a small string library with safe copy and append functions (`sstr_copy`, `sstr_cat`), a strict integer parser (`parse_int`), an in-place trimmer (`str_trim`), and a log line formatter (`log_format`) that does not fall to a format string attack. A demo program prints a log line from its argument. The tests use guard bytes behind each buffer to detect a write past the end.


## What you will learn
- Explain what a C string is and where its length comes from.
- Choose the right function from `<string.h>`, `<stdlib.h>` and `<stdio.h>`, and name the pitfalls of the old ones.
- Copy and append with size limits and detect truncation.
- Parse numbers from text with full error checking.
- Explain a format string attack and prevent it.
- Test buffer code with guard bytes, AddressSanitizer and Valgrind.


### Setup
You need GCC 13 or newer (or Clang 18), GNU Make and optionally Valgrind.
```bash
cd project            # or: cd solution
make                  # builds ./demo
make test             # builds and runs tests/test_strutil.c
make asan             # tests with AddressSanitizer + UBSan
make clean
./demo 'hello %s %d'  # prints [INFO] hello %s %d  (solution only)
```



## 1. What a C string is
- A string is a sequence of `char` that ends at the first `'\0'` (the null character, value 0). The standard library calls this a "null-terminated byte string".
- There is no string type. A string is a convention on `char` arrays. The compiler does not check it.
- `"abc"` is an array of 4 `char`: `'a'`, `'b'`, `'c'`, `'\0'`. Its type is `char[4]`. Its size is 4. Its `strlen` is 3.
```c
char a[] = "abc";          /* array of 4 char, you may change it */
const char *b = "abc";     /* pointer to a literal, do not change */
char c[8] = "abc";         /* 4 bytes used, the rest are zero */
char d[3] = "abc";         /* legal in C: no '\0' stored. Not a string! */
```
- The string `d` above is a trap. C allows an array that is exactly full with no terminator. Compilers warn with `-Wunterminated-string-initialization` in newer versions (GCC 15). Avoid it.
- Literals may be stored in read-only memory. Writing to a literal is undefined behavior. Use `const char *` for them.
- Adjacent literals join at compile time: `"Hello, " "world"` is one literal. This helps with long messages and with macros.
- Escape sequences: `\n` newline, `\t` tab, `\\` backslash, `\"` quote, `\0` null, `\x41` hex, `\101` octal, `é` and `\U0001F600` Unicode code points.
- A literal can hold `\0` inside. `"a\0b"` has size 4. String functions stop at the first zero, so they see `"a"`.
- Source: https://en.cppreference.com/w/c/language/string_literal


## 2. Characters, bytes and encodings
- `char` is a byte-sized integer type. Whether plain `char` is signed or unsigned depends on the platform (signed on x86 Linux, unsigned on many ARM systems). Use `unsigned char` or `uint8_t` for raw bytes.
- C strings have no encoding. They are bytes. Most programs today use UTF-8. In UTF-8 one character takes 1 to 4 bytes. `strlen` counts bytes, not characters.
- ASCII bytes (0 to 127) stay one byte in UTF-8. The string functions work on UTF-8 for ASCII delimiters, because no multi-byte sequence contains an ASCII byte.
- C23 adds `char8_t` (in `<uchar.h>`) and makes `u8"..."` literals have type `char8_t[]`. Older code treated `u8` literals as `char`. Most library functions still take `char *`. Check your use before you adopt `char8_t`.
- Full Unicode handling (normalization, case, width) is out of scope. Use a library such as ICU or utf8proc.
- Source: https://en.cppreference.com/w/c/string/byte, https://en.cppreference.com/w/c/23 (the `char8_t` item is a C23 feature; the details of the u8 type were NOT fetched)


## 3. The classic functions and their traps
All are in `<string.h>` unless noted.

| Function | Use | Trap |
|----------|-----|------|
| `strlen(s)` | Length without the zero. | O(n). Do not call it in a loop condition. Crashes if `s` has no zero. |
| `strcpy(d, s)` | Copy. | No size limit. Overflows `d` if `s` is longer. |
| `strncpy(d, s, n)` | Copy at most `n`. | Does NOT add a zero when `s` has `n` or more characters. Pads with zeros when `s` is short (slow for big `n`). Not a safe `strcpy`. |
| `strcat(d, s)` | Append. | No size limit. Walks `d` every time. |
| `strncat(d, s, n)` | Append at most `n` chars of `s`. | Always adds a zero, but `n` limits `s`, not the room in `d`. Easy to get wrong. |
| `strcmp(a, b)` | Compare. | Returns <0, 0, >0 (not -1/0/1). Use `== 0` for equality. |
| `strncmp(a, b, n)` | Compare a prefix. | |
| `strchr(s, c)` / `strrchr(s, c)` | First or last `c` in `s`. | Returns `nullptr` when not found. `c` is an `int` that converts to `char`. The search finds the terminator for `c == 0`. |
| `strstr(h, n)` | Find a substring. | Returns a pointer into `h`, or `nullptr`. |
| `strspn(s, set)` / `strcspn(s, set)` | Length of the prefix made of (or without) characters of `set`. | `s[strcspn(s, "\n")] = '\0'` removes a newline. |
| `strpbrk(s, set)` | First character of `set`. | |
| `strtok(s, delims)` | Split. | Changes `s`, keeps hidden state, not thread-safe, skips empty fields. Use `strtok_r` (POSIX) or write a loop with `strcspn`. |
| `memcpy(d, s, n)` | Copy bytes. | Ranges must not overlap. |
| `memmove(d, s, n)` | Copy bytes, overlap allowed. | |
| `memcmp(a, b, n)` | Compare bytes. | Do not use on structs (padding). |
| `memchr(p, c, n)` | Find a byte. | |
| `strdup(s)`, `strndup(s, n)` | Heap copy. | In C23 they are standard. You must `free` the result. |
| `memccpy(d, s, c, n)` | Copy until byte `c` (C23 standard). | Returns a pointer after the copied `c`, or `nullptr`. |
| `strerror(e)` | Text of an error number. | Not thread-safe. Use `strerror_r` (POSIX) in threaded code. |
- `strlcpy` and `strlcat` come from BSD. They are not in ISO C23. glibc has them since 2.38, hidden unless `_DEFAULT_SOURCE` is on (`/usr/include/string.h` guards them with `__USE_MISC`). For this reason the module uses the names `sstr_copy` and `sstr_cat`, so the code does not clash on any system.
- Source: https://en.cppreference.com/w/c/string/byte and https://en.cppreference.com/w/c/string/byte/strncpy


## 4. Safe copy and append: the design of `sstr_copy` and `sstr_cat`
The BSD design: take the size of the destination, never write past it, always end with a zero, and return the length that the full result would have. The caller checks `result >= size` to see if the text was cut.
```c
size_t sstr_copy(char *dst, size_t dstsize, const char *src)
{
    size_t srclen = strlen(src);
    if (dstsize > 0) {
        size_t n = srclen < dstsize - 1 ? srclen : dstsize - 1;
        memcpy(dst, src, n);
        dst[n] = '\0';
    }
    return srclen;
}
```
- `dstsize == 0` is a legal call. Write nothing. Return `strlen(src)`.
- The cut is detected by `sstr_copy(buf, sizeof buf, text) >= sizeof buf`.
- `sstr_cat` first finds the length of the string already in `dst`, but never looks past `dstsize` bytes. If `dst` has no zero inside its size, the function returns `dstsize + strlen(src)` and writes nothing.
```c
size_t dstlen = 0;
while (dstlen < dstsize && dst[dstlen] != '\0') {
    dstlen++;
}
if (dstlen == dstsize) {
    return dstsize + srclen;
}
```
- The room left is `dstsize - dstlen - 1`. Write `min(srclen, room)` bytes, then the zero.
- Many calls to `sstr_cat` on one buffer are slow (each walks the string). For long output keep a write pointer and a remaining size, or use `snprintf` with an offset.
- Do not use `sizeof` on a pointer parameter to get the buffer size. Pass the size.
- Another common design is a pointer and a length with no terminator (a "string view"): `struct sv { const char *data; size_t len; };`. It makes slicing free and avoids `strlen`. The standard library does not offer it.


## 5. `snprintf` and the printf family
- `int snprintf(char *buf, size_t size, const char *fmt, ...)` writes at most `size - 1` characters and a zero. It returns the number of characters the complete output has, without the zero. A negative result means an encoding error.
```c
char line[64];
int n = snprintf(line, sizeof line, "[%s] %s", level, message);
if (n < 0) {
    /* encoding error */
} else if ((size_t)n >= sizeof line) {
    /* output was cut; n is the size needed minus 1 */
}
```
- `snprintf(nullptr, 0, fmt, ...)` returns the size you need. Use it to size an allocation: `int n = snprintf(nullptr, 0, ...); char *p = malloc((size_t)n + 1);`.
- `sprintf` has no limit. Do not use it. `gets` was removed from C in C11. `vsnprintf` takes a `va_list` and is the base for your own logging function.
- Use `%.*s` to print a counted string: `printf("%.*s", (int)len, p);`.
- `%s` with a null pointer is undefined behavior. glibc prints `(null)` but you must not rely on it.
- `%n` writes the number of characters so far to an `int *`. It is the root of the worst format string attacks. Never let user text reach a format.
- Output to `stdout` is buffered. Use `fflush` to write it now.
- Source: https://en.cppreference.com/w/c/io/fprintf


## 6. Format string vulnerabilities
- A function like `printf(fmt, ...)` reads its arguments from where the format says. If `fmt` comes from a user, the user controls what is read.
```c
printf(user_text);          /* WRONG */
printf("%s", user_text);    /* right */
puts(user_text);            /* right (adds a newline) */
snprintf(buf, size, user_text);   /* WRONG */
snprintf(buf, size, "%s", user_text);   /* right */
```
- With the input `%x %x %x %x`, the wrong call prints values from the stack. That leaks data (for example addresses that defeat ASLR).
- With `%s`, it follows a pointer taken from the stack. It can crash the program or leak memory.
- With `%n`, it writes to memory. An attacker can build a write of any value to an address. This was a common remote attack in the 2000s.
- Defenses: use a constant format string; compile with `-Wformat -Wformat-security` (or `-Wformat=2`); on Debian and Ubuntu check which flags are on by default; use `__attribute__((format(printf, 1, 2)))` on your own printf-style functions so the compiler checks calls; avoid `%n`.
```c
__attribute__((format(printf, 2, 3)))
int log_printf(char *out, size_t size, const char *fmt, ...);
```
- `-D_FORTIFY_SOURCE=2` (with `-O2`) adds checks in glibc; it blocks `%n` in writable format strings.
- The module `log_format` takes the message as an argument to a constant format `"[%s] %s"`.
- Source: https://en.cppreference.com/w/c/io/fprintf and https://gcc.gnu.org/onlinedocs/gcc/Warning-Options.html (`-Wformat-security` section, not fetched)


## 7. Parsing numbers
- Do not use `atoi`, `atol` or `atof`. They give no error and have undefined behavior on overflow.
- Use `strtol`, `strtoll`, `strtoul`, `strtoull`, `strtod`:
```c
bool parse_int(const char *s, int *out)
{
    if (s == nullptr || *s == '\0' || isspace((unsigned char)*s)) {
        return false;
    }
    char *end = nullptr;
    errno = 0;
    long value = strtol(s, &end, 10);
    if (errno != 0 || *end != '\0' || value < INT_MIN || value > INT_MAX) {
        return false;
    }
    *out = (int)value;
    return true;
}
```
- Set `errno = 0` before the call. `strtol` sets `errno` to `ERANGE` on overflow and returns `LONG_MAX` or `LONG_MIN`.
- `end` points to the first unused character. If `end == s` no digits were read. `*end != '\0'` means trailing garbage.
- `strtol` skips leading white space and accepts a `+` or `-` sign. Base 0 accepts `0x` and `0` prefixes.
- `strtoul("-1", ...)` does not fail: it wraps. Reject a leading minus yourself.
- C23 also reads binary: `strtol("0b101", &end, 0)` gives 5 in C23 (base 0 or 2).
- Do not use `sscanf("%d")` for validation: it has the same overflow issue (undefined behavior).
- Source: https://en.cppreference.com/w/c/string/byte/strtol


## 8. Character classification: `<ctype.h>`
- The functions `isspace`, `isdigit`, `isalpha`, `isalnum`, `isupper`, `islower`, `isprint`, `ispunct`, `toupper`, `tolower` take an `int`.
- The value must be representable as `unsigned char` or be `EOF`. A negative `char` (a byte above 127 on a signed platform) is undefined behavior. Always cast:
```c
if (isspace((unsigned char)*p)) { /* ... */ }
```
- They depend on the locale. In the default "C" locale they work for ASCII only.
- `str_trim` removes white space from both ends in place with `memmove`:
```c
size_t str_trim(char *s)
{
    char *first = s;
    while (*first != '\0' && isspace((unsigned char)*first)) {
        first++;
    }
    size_t len = strlen(first);
    while (len > 0 && isspace((unsigned char)first[len - 1])) {
        len--;
    }
    memmove(s, first, len);
    s[len] = '\0';
    return len;
}
```
- Source: https://en.cppreference.com/w/c/string/byte/isspace


## 9. Reading text: `fgets`, `getline`, `scanf`
- `fgets(buf, size, stream)` reads at most `size - 1` characters and keeps the newline. It returns `nullptr` at end of file or on error.
```c
char line[256];
if (fgets(line, sizeof line, stdin) != nullptr) {
    line[strcspn(line, "\n")] = '\0';
}
```
- If the line is longer than the buffer, the rest is still in the stream. Check if the buffer has a newline: if not (and not at end of file), the line was cut.
- `getline` (POSIX, needs `_POSIX_C_SOURCE 200809L`) allocates the buffer. You `free` it.
- `scanf("%s", buf)` has no limit. Use a width: `scanf("%63s", buf)` for a 64-byte buffer. Better, use `fgets` and then parse.
- Source: https://en.cppreference.com/w/c/io/fgets and https://man7.org/linux/man-pages/man3/getline.3.html (not fetched)


## 10. Buffer overflows: causes and patterns
- Off by one: `char buf[5]; strcpy(buf, "hello");` needs 6 bytes.
- Missing terminator: `strncpy` that fills the buffer and leaves no zero.
- Wrong size: `sizeof(p)` for a pointer gives 8, not the buffer size. `sizeof buf` for an array gives the array size.
- Trusting input lengths: a length that comes from a file or network is attacker data. Check it before use.
- Integer overflow in a size: `n * size` that wraps. Use `ckd_mul` (`<stdckdint.h>`) to check it.
- A stack overflow of a local array can overwrite the return address. This is the base of stack smashing attacks. Mitigations: stack protector (`-fstack-protector-strong`), non-executable stack, ASLR, `_FORTIFY_SOURCE`. They do not replace correct code.
- Test technique used here: put a few guard bytes after the buffer and check them after the call. The test struct is
```c
struct guarded {
    char buf[16];
    unsigned char guard[8];
};
```
  Writes past `buf` change `guard`. AddressSanitizer finds the same errors on its own, but the guard test works without tools.
- Compile warnings that help: `-Wall -Wextra`, `-Wstringop-overflow`, `-Wformat-overflow`, `-Warray-bounds`, `-Wformat-truncation`.
- Source: https://gcc.gnu.org/onlinedocs/gcc/Warning-Options.html (not fetched)


## 11. Common string recipes
- Remove a newline: `s[strcspn(s, "\n")] = '\0';`
- Split without `strtok`: loop with `strcspn(p, ",")` and copy each token with a length.
- Join with a separator: compute the size first (sum of lengths plus separators plus 1), allocate once, `memcpy` each part.
- Case-insensitive compare: `strcasecmp` is POSIX (`<strings.h>`). In pure C write a loop with `tolower((unsigned char)c)`.
- Starts with: `strncmp(s, prefix, strlen(prefix)) == 0`.
- Ends with: compare `s + len - plen` with the suffix after a length check.
- Copy a string to the heap: `strdup(s)` (C23) or `malloc(strlen(s) + 1)` then `memcpy`.
- Number to text: `snprintf(buf, size, "%d", n)`. There is no standard `itoa`.


## 12. Strings and `const`
- A `const char *` promises not to change the characters. Use it for every input string parameter.
- A function that returns a pointer into its input should return `const char *` if the input was `const`. The library function `strchr` returns `char *` even for a `const char *` argument (the C23 library uses generic selection to fix this in modern headers: `strchr` of a `const char *` returns a `const char *` in C23). Compile with `-Wall -Wextra -Wpedantic` to see the effect.
- Do not cast away `const` to write.


## 13. Testing string code
- Test the edges: empty string, one character, exactly full buffer, one byte too long, `size` 0, `size` 1.
- Test that the buffer content after the zero stays unchanged (guard bytes).
- Run all tests with AddressSanitizer (`make asan`). It stops at the first bad access with a stack trace.
- A string function with a crash in the starter is not a failure of the tests. The vulnerable `log_format` in `project/` can crash under ASan, which is the lesson.


## Coming from another language
- Java, Python, JavaScript: strings are objects with a length, they are immutable, and they hold Unicode text. A C string is a mutable byte array with a zero at the end. The length is not stored, and nothing checks bounds.
- In those languages, `a + b` makes a new string. In C you reserve the space and copy, and you check that it fits.
- In those languages, formatting uses a template with checked arguments. In C a wrong argument is undefined behavior.


## Project tasks
1. `sstr_copy` (`TODO(1)`). Bounded copy that always terminates and returns the source length. Hints: compute `srclen` first; `dstsize == 0` writes nothing; use `memcpy` with the smaller length. Tests: normal copy, truncation, size 0, size 1, empty source, guard bytes.
2. `sstr_cat` (`TODO(2)`). Bounded append. Hints: find `dstlen` with a limit; return `dstsize + srclen` when no zero is found; compute the room as `dstsize - dstlen - 1`. Tests: normal append, truncation, `dstsize` 0, unterminated destination, guard bytes.
3. `parse_int` (`TODO(3)`). Strict parse with `strtol`. Hints: the five checks in section 7; set `errno = 0` first; keep `*out` on failure. Tests: valid numbers, the limits of `int`, empty, spaces, trailing text, `nullptr`.
4. `str_trim` (`TODO(4)`). Trim both ends in place. Hints: cast to `unsigned char`; use `memmove`. Tests: spaces, tabs, newlines, only spaces, empty, inner spaces, a byte above 127.
5. `log_format` (`TODO(5)`). Format `[LEVEL] message` safely. Hints: constant format string `"[%s] %s"`; return the `snprintf` value. Tests: a normal line, a message with `%d` and `%x` that must stay unchanged, and a too-small buffer.


## Run the tests
```bash
cd solution
make test      # expect: 55 passed, 0 failed
make asan      # expect: 55 passed, 0 failed
```
In `project/` the tests fail until you finish the tasks (`23 passed, 32 failed`). `make asan` in `project/` stops with an AddressSanitizer report because the starter `log_format` uses the message as a format. Fix TODO(5) first to see it go.


## Common mistakes
- You use `strncpy` as if it were a safe `strcpy`. It may leave the buffer without a zero.
- You test truncation with `>` instead of `>=`.
- You use `sizeof` on a pointer parameter.
- You call `isspace` or `toupper` with a negative `char`.
- You use `atoi` and cannot tell "0" from an error.
- You pass user text as the format string.
- You forget the byte for the zero when you allocate.


## Going further
- Write `sstr_join(char *dst, size_t size, const char *const *parts, size_t n, const char *sep)` with truncation detection.
- Write a `string view` type (`pointer + length`) with `sv_split` and `sv_trim` that never copy.
- Write a `vsnprintf`-based `log_printf` with `__attribute__((format(printf, ...)))` and see the compiler warning for a wrong call.
- Run the project `log_format` with `./demo '%x %x %x %x'` after you replace the `snprintf` call with an unsafe one, and read the output. Then fix it. (Do this only on your own machine.)


## Verification status
Run on 2026-12-14 with GCC 14.2.0 (Debian, glibc 2.41):
- `cd solution && make test`: `55 passed, 0 failed`; no warnings with `-std=c23 -Wall -Wextra -Wpedantic`.
- `cd solution && make asan`: `55 passed, 0 failed`; no sanitizer report.
- `cd solution && ./demo '50%d%s'`: prints `[INFO] 50%d%s`.
- `cd project && make test`: builds with no warnings; tests fail as designed (`23 passed, 32 failed`).
- `cd project && make asan`: AddressSanitizer reports a stack-buffer-overflow in the starter `log_format` (the planted format string fault).
- `diff -r solution/tests project/tests`: identical.
- Checked in the local header: `strlcpy` is declared in `/usr/include/string.h` under `__USE_MISC`; `strdup`, `strndup`, `memccpy` are present; `char8_t` is declared in `uchar.h` for C23.
- NOT RUN: Clang build of this module; Valgrind run; GCC 15.
- NOT CHECKED against a source: the C23 `strtol` binary prefix claim, the C23 const-preserving `strchr`, the `-Wunterminated-string-initialization` flag name and GCC version, the claim that `_FORTIFY_SOURCE` blocks `%n` in writable format strings. Check them before you teach them as fact.


## Sources
Checked with WebFetch on 2026-12-14:
- https://en.cppreference.com/w/c/23: C23 feature list (`char8_t`, `memccpy`, `strdup` family are C23 library items as listed there only in general; the exact signatures come from the local glibc headers).
Checked in the local system headers (`/usr/include/string.h`, `/usr/include/uchar.h`, glibc 2.41): `strlcpy`, `strdup`, `memccpy`, `char8_t`.
Listed, not fetched (treat as unchecked):
- https://en.cppreference.com/w/c/string/byte
- https://en.cppreference.com/w/c/string/byte/strncpy
- https://en.cppreference.com/w/c/string/byte/strtol
- https://en.cppreference.com/w/c/string/byte/isspace
- https://en.cppreference.com/w/c/io/fprintf
- https://en.cppreference.com/w/c/io/fgets
- https://en.cppreference.com/w/c/language/string_literal
- https://man7.org/linux/man-pages/man3/getline.3.html
- https://gcc.gnu.org/onlinedocs/gcc/Warning-Options.html
- https://www.open-std.org/jtc1/sc22/wg14/www/docs/n3220.pdf
My own design: the `sstr_*` API, `log_format`, the guard-byte test technique, the tests.

Content without a source is the author's own design.
