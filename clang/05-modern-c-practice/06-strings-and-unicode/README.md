# Strings and Unicode in Modern C

> **Level:** Intermediate · **Time:** 5-6 hours · **Tested with:** ISO C23; gcc 14.2 and clang 19 (`-std=c23`); glibc 2.41 (`<uchar.h>` with `mbrtoc8`)

## What you will build

You build two small libraries.

The first library is a string view (`sv`). A string view is a pointer and a length. It has no copy and no terminating zero. It has compare, search, trim, split, and copy functions.

The second library is a strict UTF-8 toolkit. UTF-8 is a text encoding. The toolkit has these parts:

- a decoder that rejects all invalid forms,
- a validator,
- a code point counter,
- an encoder,
- a converter from UTF-8 to UTF-16,
- a safe truncation function that never cuts a character in half.

## What you will learn

- Explain the cost and the risks of null-terminated strings, and use a view that carries its length.
- Use `snprintf`, `memccpy`, `strndup`, and the other bounded functions with correct error checks.
- Describe how UTF-8 stores a code point, and which byte sequences are invalid.
- Write a strict UTF-8 decoder and encoder.
- Use `char8_t`, `char16_t`, `char32_t`, and the C23 `u8` literals with the right types.
- Explain why Annex K (the bounds-checking functions) is rarely used.

## Before you start

Prerequisites (skills):

- You can write C functions with `char *` and `size_t` parameters.
- You know that a C string is an array of `char` that ends with a zero byte.
- You can allocate and free memory with `malloc` and `free`.
- You know what a byte and a hexadecimal number are.
- You can read a `Makefile` with the targets `all`, `test`, `asan`, and `clean`.

Setup:

1. Install the tools. You need `gcc` 14 or `clang` 19, and `make`. You also need glibc 2.41, or another C library with the C23 `<uchar.h>` header.
2. Run these commands in the `solution` folder or the `project` folder.

```sh
cd solution          # or: cd project
make test            # AddressSanitizer + UBSan build, runs the 8 tests
make asan
make clean
```

3. To use another compiler, run `make test CC=clang`.

## 1. What a C string is

A C string is an array of `char` that ends with the first byte whose value is 0. This byte is the terminator, and it is written `'\0'`. There is no string type in C. A `char *` points to the first byte. The standard library functions in `<string.h>` read until they find the terminator.

Consequences:

- `strlen` costs O(n). If you call it in a loop condition, the loop costs O(n squared).
- A string cannot hold a zero byte.
- If the terminator is missing, `strlen`, `strcpy`, `printf("%s")`, and other functions read past the end of the array. This is UB.
- The caller must know the buffer size. The string does not carry its size.
- Concatenation and copy need a destination of the right size. This is the root of the classic buffer overflow.

String literals have type `char[N]`, where `N` includes the terminator. Writing to a literal is UB. Assign literals to a `const char *`.

```c
const char *greeting = "hello";      /* 6 bytes: 'h' 'e' 'l' 'l' 'o' '\0' */
char buf[] = "hello";                /* a writable copy of 6 bytes */
```

`char` can be signed or unsigned. Convert a character to `unsigned char` before you pass it to `isalpha` or to the other `<ctype.h>` functions: `isalpha((unsigned char)c)`. A negative argument, except `EOF`, is UB.

## 2. The standard string functions and their traps

| Function | Trap | Better |
|---|---|---|
| `gets` | removed from the language in C11 | `fgets` |
| `strcpy`, `strcat` | no bound check | `snprintf`, or `memcpy` after a length check |
| `strncpy` | may leave the result without a terminator; pads the rest with zeroes | a checked `memcpy` plus an explicit terminator |
| `strncat` | the count is the space to append, not the buffer size | `snprintf` |
| `sprintf` | no bound check | `snprintf` |
| `snprintf` | returns the length it **would** write; truncates silently | compare the result with the buffer size |
| `strtok` | modifies the input and keeps hidden state (not thread-safe) | `strtok_r` (POSIX), or a view-based split (section 5) |
| `strlen` | O(n) | keep the length |
| `atoi` | no error report | `strtol` with `errno` and `endptr` checks |

The `snprintf` pattern:

```c
char buf[32];
int n = snprintf(buf, sizeof buf, "id=%d", id);
if (n < 0 || (size_t)n >= sizeof buf) {
    /* error or truncated */
}
```

Standard C has no `strlcpy` and no `strlcat`. Some systems provide them. BSD provides them, and glibc provides them from version 2.38. They are not in C23. This module did NOT verify them for C2y. Do not rely on them in portable code.

## 3. New in C23: `strdup`, `strndup`, `memccpy`

C23 adds three functions that POSIX had before. Sources: https://en.cppreference.com/w/c/string/byte/memccpy and the string library overview at https://en.cppreference.com/w/c/string/byte

- `char *strdup(const char *s)`: allocates `strlen(s) + 1` bytes with `malloc`, and copies the string. The caller frees the result.
- `char *strndup(const char *s, size_t n)`: copies at most `n` bytes, and always adds a terminator. It never reads more than `n` bytes of `s`.
- `void *memccpy(void *restrict dest, const void *restrict src, int c, size_t count)`: copies bytes until it has copied `(unsigned char)c`, or until it has copied `count` bytes. It returns a pointer just after the copied `c` in `dest`. It returns a null pointer if `c` was not found.

```c
char *copy = strndup(text, 16);
if (copy == nullptr) {
    /* out of memory */
}
free(copy);
```

`memccpy` is the base for a safe concatenation:

```c
char out[64];
char *end = out + sizeof out;
char *p = memccpy(out, "name=", '\0', sizeof out);
if (p != nullptr) {
    p = memccpy(p - 1, "Alice", '\0', (size_t)(end - p + 1));
}
if (p == nullptr) {
    out[sizeof out - 1] = '\0';       /* truncated */
}
```

Facts and traps:

- `memccpy` does not stop at a zero byte unless you pass `'\0'` as `c`. If your stop byte is not zero, and `src` is a shorter string, `memccpy` reads past the end of `src`. Limit the count first. The `copy_until` task does this with `memchr`.
- Source and destination must not overlap.
- Both pointers must be valid, even for a count of zero.
- A local check on this machine showed that `strdup`, `strndup`, and `memccpy` compile with `-std=c23` in gcc 14.2 and clang 19, with glibc 2.41. Observed.

## 4. String views: pointer and length

A string view (`sv`) names a range of bytes that another owner keeps:

```c
typedef struct sv {
    const char *data;
    size_t len;
} sv;
```

Benefits:

- The length is O(1). A substring is O(1). It needs no copy and no allocation.
- A view works for text that has no terminator. Examples are a slice of a buffer, a field of a network message, and a part of a file in memory.
- A function that takes an `sv` cannot overflow a buffer. It does not scan for a terminator that might be missing.

Rules:

1. A view **borrows** the bytes. It is valid only while the owner keeps the bytes alive and unchanged. Do not return a view of a local buffer. Do not keep a view after the buffer is freed or reallocated.
2. A view is not a C string. Do not pass `v.data` to a function that needs a terminator, unless you know that a terminator follows. Copy the view first with `sv_to_cstr`.
3. Keep `data` valid for `len == 0` where you can. Write code that never calls `memcmp(nullptr, ..., 0)`. Passing a null pointer to `memcmp` or `memcpy` is UB, even with a zero count.
4. Pass views by value. A view is two words.
5. Use `size_t` for lengths, and an unsigned "not found" value (`SV_NPOS`).

C has no standard string view. C++ has `std::string_view`. Many C libraries have a similar pair of types, for example `Slice` and `StringView`. As far as this module checked, the C2y papers of WG14 do not add a string view (NOT verified).

## 5. Core view operations

Compare, prefix test, and substring (task 1):

```c
bool sv_eq(sv a, sv b)
{
    return a.len == b.len && (a.len == 0 || memcmp(a.data, b.data, a.len) == 0);
}

sv sv_substr(sv s, size_t pos, size_t len)
{
    if (pos >= s.len) {
        return (sv){s.data + s.len, 0};
    }
    size_t avail = s.len - pos;
    return (sv){s.data + pos, len < avail ? len : avail};
}
```

Notes: `s.data + s.len` is a valid one-past-the-end pointer. Clamping prevents overflow in `pos + len`. Never compute `pos + len` and compare the result. The sum can wrap.

Split (task 2):

```c
sv sv_split_next(sv *rest, char delim)
{
    if (rest->data == nullptr) {
        return (sv){};
    }
    const char *hit = rest->len == 0 ? nullptr : memchr(rest->data, delim, rest->len);
    sv token = {rest->data, hit == nullptr ? rest->len : (size_t)(hit - rest->data)};
    if (hit == nullptr) {
        *rest = (sv){};
    } else {
        rest->data = hit + 1;
        rest->len -= token.len + 1;
    }
    return token;
}
```

Use:

```c
sv rest = sv_from_cstr("a,bb,,ccc");
for (sv tok; (tok = sv_split_next(&rest, ',')).data != nullptr;) {
    /* tokens: "a", "bb", "", "ccc" */
}
```

This function does the work of `strtok`, but it has no hidden state, and it does not write to the input. Empty fields stay visible.

Copy out when you need a C string (task 3):

```c
char *sv_to_cstr(sv s)
{
    size_t bytes;
    if (ckd_add(&bytes, s.len, (size_t)1)) {
        return nullptr;
    }
    char *p = malloc(bytes);
    if (p == nullptr) {
        return nullptr;
    }
    if (s.len > 0) {
        memcpy(p, s.data, s.len);
    }
    p[s.len] = '\0';
    return p;
}
```

The `copy_until` function copies a field into a fixed buffer. It reports truncation:

```c
bool copy_until(char *dst, size_t cap, const char *src, char stop)
{
    if (cap == 0) {
        return false;
    }
    const char *nul = memchr(src, '\0', cap - 1);
    size_t n = nul != nullptr ? (size_t)(nul - src) : cap - 1;
    char *end = memccpy(dst, src, (unsigned char)stop, n);
    if (end != nullptr) {
        end[-1] = '\0';
        return true;
    }
    dst[n] = '\0';
    return src[n] == '\0';
}
```

The `memchr` call finds the terminator and stops at it. So `memccpy` never reads past the string. The result is `true` if the whole text up to `stop`, or up to the end, fits.

## 6. Encodings: what Unicode is

- **Unicode** is a table of **code points**. Code points are numbers from `U+0000` to `U+10FFFF`. There are 1,114,112 values. A code point is not always one visible character. A visible unit, called a "grapheme cluster", can be several code points. For example, `e` plus a combining accent is two code points.
- **Surrogates** `U+D800` to `U+DFFF` are reserved for UTF-16. They are not valid scalar values. A scalar value is a code point that is not a surrogate.
- An **encoding** maps code points to bytes. UTF-8 uses 1 to 4 bytes. UTF-16 uses 1 or 2 units of 16 bits. UTF-32 uses 1 unit of 32 bits.
- UTF-8 is the encoding of the web, of most Unix files, and of most network protocols. It is compatible with ASCII. Bytes below `0x80` are ASCII.
- A byte order mark (`U+FEFF`) at the start of a file is optional in UTF-8. It is not a recommended practice.

Text work is hard in three layers. C helps with the first layer only:

1. Bytes and code points. This module covers this layer.
2. Normalization (`é` as one code point, or as two), case mapping, collation, and grapheme and word boundaries. Use a library, such as ICU or utf8proc.
3. Locale rules and display (fonts and bidirectional text).

`strlen` counts bytes. `toupper` works on single bytes of the current locale, and it gives wrong results for UTF-8. `strcmp` compares bytes. It does not compare in dictionary order.

## 7. UTF-8 in detail

Sources: RFC 3629 (https://www.rfc-editor.org/rfc/rfc3629, named. NOT fetched in this module) and the Unicode standard, chapter 3.

| Code point range | Bytes | Byte pattern |
|---|---|---|
| `U+0000` to `U+007F` | 1 | `0xxxxxxx` |
| `U+0080` to `U+07FF` | 2 | `110xxxxx 10xxxxxx` |
| `U+0800` to `U+FFFF` | 3 | `1110xxxx 10xxxxxx 10xxxxxx` |
| `U+10000` to `U+10FFFF` | 4 | `11110xxx 10xxxxxx 10xxxxxx 10xxxxxx` |

The `x` bits hold the code point. The most significant bits come first.

Examples:

| Character | Code point | UTF-8 bytes |
|---|---|---|
| `a` | `U+0061` | `61` |
| `é` | `U+00E9` | `C3 A9` |
| `€` | `U+20AC` | `E2 82 AC` |
| `😀` | `U+1F600` | `F0 9F 98 80` |

**Invalid sequences that a strict decoder must reject:**

1. A continuation byte (`10xxxxxx`) where a start byte is expected.
2. Start bytes `0xC0` and `0xC1`. They could encode only code points below `0x80`. This is an overlong form.
3. Start bytes `0xF5` to `0xFF`. They would give values above `U+10FFFF`.
4. A start byte that is not followed by the right number of continuation bytes. Or a sequence that the end of the data cuts.
5. Overlong forms of 3 and 4 bytes. An example is `E0 80 AF`, which is `/` written in 3 bytes.
6. Surrogates (`ED A0 80` to `ED BF BF`).
7. Values above `U+10FFFF`. An example is `F4 90 80 80`.

Strictness matters because attackers used overlong forms to bypass security checks. A filter that looks for `/` in the bytes misses `C0 AF`. A lax decoder then turns `C0 AF` into `/` later. Always validate once, at the border, and reject invalid input.

The decoder of task 4:

```c
utf8_status utf8_decode(sv s, size_t *pos, char32_t *cp)
{
    size_t i = *pos;
    if (i >= s.len) {
        return UTF8_END;
    }
    const unsigned char *d = (const unsigned char *)s.data;
    unsigned char b0 = d[i];
    size_t need;
    char32_t value;
    if (b0 < 0x80) {
        *cp = b0;
        *pos = i + 1;
        return UTF8_OK;
    } else if (b0 >= 0xC2 && b0 <= 0xDF) {
        need = 2;
        value = b0 & 0x1Fu;
    } else if (b0 >= 0xE0 && b0 <= 0xEF) {
        need = 3;
        value = b0 & 0x0Fu;
    } else if (b0 >= 0xF0 && b0 <= 0xF4) {
        need = 4;
        value = b0 & 0x07u;
    } else {
        *pos = i + 1;
        return UTF8_INVALID;
    }
    /* check length, continuation bytes, then overlong, surrogate, and range */
    /* ... */
}
```

Design points:

- Read the bytes as `unsigned char`. Never shift a negative `char`.
- Check the remaining length **before** you read the continuation bytes.
- On an error, advance by exactly one byte. This lets the caller skip the bad byte and resume. The Unicode standard recommends that the "maximal subpart" of an invalid sequence is replaced by one `U+FFFD`. The one-byte rule is simpler. It can give more replacement characters.
- A decoder that returns a status and a position is easy to loop over. The valid check, the count, and the conversion all use it.

Counting and validating are loops over the decoder. `utf8_count` returns `SIZE_MAX` for invalid text. So a valid empty string (count 0) differs from an error.

**Do not split a sequence.** Truncating a buffer at a byte count can cut a character in the middle. Cut at a character boundary instead. A byte is a continuation byte when `(b & 0xC0) == 0x80`. So step back while the byte at the cut is a continuation byte (task 8):

```c
sv utf8_truncate(sv s, size_t max_bytes)
{
    if (s.len <= max_bytes) {
        return s;
    }
    size_t cut = max_bytes;
    while (cut > 0 && ((unsigned char)s.data[cut] & 0xC0u) == 0x80u) {
        cut--;
    }
    return (sv){s.data, cut};
}
```

The check looks at the byte **at** index `cut`. That is the first byte that would be dropped. If that byte is a continuation byte, the character that starts earlier would be cut.

The encoder (task 6) uses shifts and masks. It returns 0 for surrogates and for values above `U+10FFFF`:

```c
if (cp < 0x80)   { out[0] = (char)cp; return 1; }
if (cp < 0x800)  { out[0] = (char)(0xC0 | (cp >> 6));
                   out[1] = (char)(0x80 | (cp & 0x3F)); return 2; }
```

Use `char out[static 4]` (C99) to tell the compiler that the caller gives at least 4 bytes.

## 8. UTF-16

UTF-16 uses 16-bit units. A code point below `U+10000` is one unit. Other code points use a **surrogate pair**. Subtract `0x10000` from the code point to get a 20-bit value `v`. The first unit is `0xD800 + (v >> 10)`. The second unit is `0xDC00 + (v & 0x3FF)`.

Example: `U+1F600` gives `v = 0xF600`, high unit `0xD83D`, and low unit `0xDE00`.

Windows APIs, Java, and JavaScript strings use UTF-16. Convert at the border (task 7). Check the output capacity before each write. Return an error code, not a truncated result.

## 9. The C character types for Unicode

| Type | Header | Meaning | C23 detail |
|---|---|---|---|
| `char` | built in | one byte. The signedness is set by the implementation. | |
| `wchar_t` | `<stddef.h>` | wide character. 16 bits on Windows and 32 bits on Linux. The encoding is implementation-defined. | avoid in portable code |
| `char8_t` | `<uchar.h>` | UTF-8 code unit. Same as `unsigned char`. | new in C23 |
| `char16_t` | `<uchar.h>` | UTF-16 code unit | `u'x'`, `u"..."` |
| `char32_t` | `<uchar.h>` | UTF-32 code unit | `U'x'`, `U"..."` |

Source: https://en.cppreference.com/w/c/language/arithmetic_types (it lists `char8_t` as new in C23. The page does not state its underlying type, which is `unsigned char` in the standard. NOT re-checked in N3220.)

Literals:

```c
const char8_t *a = u8"héllo";        /* C23: array of char8_t */
char8_t c = u8'a';                         /* C23: UTF-8 character constant */
const char16_t *b = u"x\U0001F600";        /* UTF-16 */
const char32_t *d = U"x\U0001F600";        /* UTF-32 */
```

**The C23 type change of `u8` literals.** Before C23, `u8"..."` had type `char[N]`. In C23, it has type `char8_t[N]`, which is an array of `unsigned char`. The effects are these:

- `const char *s = u8"text";` now needs a cast: `(const char *)u8"text"`. Without the cast, gcc and clang with `-std=c23` warn about a pointer type mismatch.
- `strlen`, `printf`, and other `char *` functions need a cast.
- The `sv_from_u8` helper in this module does the cast in one place.
- `u8` character constants (`u8'a'`) are new in C23. Support: gcc 10 for `u8` character constants, gcc 13 for the literal type change, and clang 19 for `char8_t`. Sources: https://gcc.gnu.org/projects/c-status.html and https://clang.llvm.org/c_status.html

A check on this machine (gcc 14.2, clang 19.1.7, `-std=c23`): `sizeof(u8"é")` is 3 (two bytes and the terminator). `sizeof(char8_t)` is 1. `u8'a'` is 97. Observed.

The execution character set of ordinary strings (`"..."`) is implementation-defined. gcc and clang use UTF-8 by default. A `é` universal character name in an ordinary literal becomes bytes in the execution encoding. Use `u8` literals when you need UTF-8, and the compiler might not default to it. An example is MSVC without `/utf-8`.

## 10. Conversions with `<uchar.h>`

| Function | Direction |
|---|---|
| `mbrtoc8`, `c8rtomb` | multibyte (current locale) to and from UTF-8 (C23) |
| `mbrtoc16`, `c16rtomb` | multibyte to and from UTF-16 |
| `mbrtoc32`, `c32rtomb` | multibyte to and from UTF-32 |

Source: https://en.cppreference.com/w/c/string/multibyte/mbrtoc8

```c
size_t mbrtoc8(char8_t *restrict pc8, const char *restrict s, size_t n, mbstate_t *restrict ps);
```

Return values: `0` for a null character. `1` to `n` for the number of input bytes consumed. `(size_t)-3` when the function delivers a further code unit of a character that it has already read. No input is consumed in this case. `(size_t)-2` for input that is incomplete, but valid so far. `(size_t)-1` for an encoding error. In that case, `errno` is `EILSEQ`.

Facts:

- These functions convert **from the encoding of the current locale**. A program that did not call `setlocale(LC_ALL, "")` is in the `"C"` locale. In a check on this machine, `mbrtoc8` on the two bytes `C3 A9` in the `"C"` locale returned `(size_t)-1`. Observed. Set a UTF-8 locale first, if one is installed.
- The state object `mbstate_t` must start zeroed. Keep it between calls for one string.
- These functions work code point by code point. They are slow for bulk work. A hand-written UTF-8 decoder (this module) is faster, and it does not depend on the locale.
- Text that you read from a file or a socket may not be in the locale encoding. Treat the encoding of the protocol as the truth.

## 11. Annex K: bounds-checking interfaces

C11 added an optional Annex K. It has functions such as `strcpy_s`, `strncpy_s`, `fopen_s`, `gets_s`, and `printf_s`. These functions take the destination size, check it, and call a **constraint handler** on error. The types are `errno_t` and `rsize_t`. An implementation that supports Annex K defines `__STDC_LIB_EXT1__`. The program defines `__STDC_WANT_LIB_EXT1__` before the include, to ask for Annex K. Source: https://en.cppreference.com/w/c/error (checked: optional, `__STDC_LIB_EXT1__`, named implementations). The `__STDC_WANT_LIB_EXT1__` rule is from memory of the standard. NOT checked here.

Status:

- Annex K is optional. gcc 14.2 with glibc 2.41 does not define `__STDC_LIB_EXT1__`. Observed: the check printed "no annex K".
- The cppreference page names these implementations: Safe C, Slibc, Watcom C, and an incompatible set in Visual Studio.
- WG14 document N1967, "Field Experience With Annex K — Bounds Checking Interfaces" (2015), reports that Annex K was rarely implemented and rarely used. It proposes to remove or deprecate Annex K. This module names the document from memory and did NOT fetch it. Check https://www.open-std.org/jtc1/sc22/wg14/ for the current status before you quote it.
- Reasons given in the field: the Microsoft version differs from the standard. The global constraint handler is a hidden shared state. The sized functions still need the right size from the caller. The design does not fix the root cause, which is that the pointer does not carry a size.

Practical advice: use `snprintf`, `memcpy` with checked sizes, `memccpy`, and length-carrying views. Use the `_s` functions only when your platform requires them. Some Windows code bases do.

## 12. A checklist for text code

1. Decide the encoding at each border (file, network, API). Document it. Use UTF-8 by default.
2. Validate input once, at the border. Reject or replace invalid sequences.
3. Keep text as a `(pointer, length)` pair inside the program. Create C strings only at the borders of APIs that need them.
4. Never count characters with `strlen`. Count bytes for memory, count code points for iteration, and use a library for what the user sees.
5. Never cut UTF-8 text at an arbitrary byte.
6. Compare with `memcmp` for equality of bytes. Use a normalization library before you compare text from users.
7. Check every `snprintf` result.
8. Test with empty text, text with a zero byte inside, 1-, 2-, 3-, and 4-byte characters, `U+10FFFF`, and all invalid forms from section 7.

## Coming from another language

- Python 3, JavaScript, Java: a string is a sequence of characters (code points or UTF-16 units) with a length. In C, a string is bytes. The length means bytes, and the encoding is your job.
- Go: a `string` is an immutable (pointer, length) pair of UTF-8 bytes. Your `sv` is the same idea.
- Rust: `&str` is a UTF-8 view that is always valid. Your `sv` is not checked until you call `utf8_valid`.

## Project tasks

Work in `project/`. Each task has a `TODO(n)` comment. All code compiles. The stubs return placeholders, so the tests fail until you finish.

1. **sv basics** (`sv_from_cstr`, `sv_eq`, `sv_starts_with`, `sv_substr`) in `src/sv.c`. Goal: view operations that never read outside the view, and never pass a null pointer to `memcmp`. Test: equality, empty views, prefix, a clamped substring, and `nullptr`.
2. **trim, find, split** (`sv_trim`, `sv_find`, `sv_split_next`). Goal: ASCII trim. The first match, or `SV_NPOS`. Token iteration that keeps empty fields and ends with `data == nullptr`. Test: `"a,bb,,ccc"` gives four tokens.
3. **copy out** (`sv_to_cstr`, `copy_until`). Goal: a `malloc` copy with `ckd_add`. A bounded copy with `memccpy` that reports truncation. Hint: limit the count with `memchr` for the terminator. Test: the empty view, a stop byte, no stop byte, too long, and `cap == 0`.
4. **utf8_decode** in `src/utf8.c`. Goal: a strict decoder. Test: valid 1- to 4-byte characters. 12 invalid inputs, and each must advance by 1.
5. **utf8_valid and utf8_count**. Goal: loops over the decoder. Test: `U+10FFFF` is valid. Overlong, surrogate, and truncated text are invalid. The count is 4 for `aé€😀`. The result is `SIZE_MAX` for invalid text.
6. **utf8_encode**. Goal: a 1- to 4-byte encoder. Return 0 for invalid values. Test: known bytes, boundary values, and a round trip for many values.
7. **utf8_to_utf16**. Goal: convert with surrogate pairs and capacity checks. Test: `€` is one unit. `😀` is `D83D DE00`. Capacity 2 is too small for `x😀`.
8. **utf8_truncate**. Goal: the longest prefix of at most `max_bytes` bytes that ends at a character boundary. Test: cuts at 9, 7, 5, and 2 bytes of `aé€😀`.

## Run the tests

```sh
cd solution && make test
```

Expected result for `solution/`: `8 passed, 0 failed`. For `project/` at the start: `0 passed, 8 failed`. The tests run with AddressSanitizer. So an out-of-bounds read in a view operation fails the test.

## Common mistakes

- You call `strlen` on a buffer that has no terminator.
- You use `strncpy`, and you forget the terminator.
- You pass a `char` to `isalpha` without a cast to `unsigned char`.
- You decode UTF-8 with a signed `char` and a right shift.
- You accept `C0 AF` or a surrogate. This is a security bug.
- You cut a UTF-8 text at a byte count, and you get an invalid tail.
- You return a view of a local buffer.
- You compute `pos + len` and compare the result. The sum can wrap.
- You assume that `mbrtoc8` converts UTF-8 in the `"C"` locale.

## Going further

- Replace the one-byte resynchronization rule with the "maximal subpart" rule from the Unicode standard, and test it.
- Write `utf8_to_utf32` and `utf16_to_utf8`. Check for lone surrogates.
- Write `sv_split_lines` that handles `\n` and `\r\n`.
- Fuzz `utf8_decode` with random bytes, and compare it with `mbrtoc8` in a UTF-8 locale.

## Verification status

- `make test` in `solution/` with gcc 14.2.0 (ASan and UBSan, `-O1`, `-Wall -Wextra -Wpedantic`): `8 passed, 0 failed`, no warnings. PASSED.
- `make test CC=clang` in `solution/` with clang 19.1.7: `8 passed, 0 failed`. PASSED.
- `make asan` in `solution/` with gcc 14.2.0: `8 passed, 0 failed`. PASSED.
- `make test` in `project/` with gcc 14.2.0: `0 passed, 8 failed`. As expected.
- Local probe with gcc 14.2.0 and clang 19.1.7 (`-std=c23`): `strdup`, `strndup`, and `memccpy` are available. `u8"é"` has `sizeof` 3. `char8_t` has size 1. `u8'a'` is 97. `__STDC_LIB_EXT1__` is not defined. `mbrtoc8` returned `(size_t)-1` in the `"C"` locale. Observed.
- A first draft of `copy_until` used `strnlen` (POSIX, not C23), and it failed to compile. It was replaced by `memchr`. Observed.
- NOT RUN: tests in a UTF-8 locale, where `mbrtoc8` returns real conversions. MSVC. The Unicode conformance test files for UTF-8 decoding.
- RFC 3629 and N1967 are named from memory, and NOT fetched.

## Sources

- https://en.cppreference.com/w/c/string/multibyte/mbrtoc8 (checked: signature, return values, C23, locale-based input).
- https://en.cppreference.com/w/c/string/byte/memccpy (checked: semantics, return value, C23, overlap rule, and `strdup` and `strndup` listed as C23).
- https://en.cppreference.com/w/c/error (checked: Annex K is optional, `__STDC_LIB_EXT1__`, named implementations).
- https://en.cppreference.com/w/c/language/arithmetic_types (checked: `char8_t` is new in C23).
- https://gcc.gnu.org/projects/c-status.html (checked: `u8` character constants in GCC 10, and the `char8_t` literal type in GCC 13).
- https://clang.llvm.org/c_status.html (checked: `char8_t` in clang 19).
- https://www.rfc-editor.org/rfc/rfc3629 (UTF-8 definition. Named, NOT fetched. The byte table is the well-known encoding.)
- https://www.open-std.org/jtc1/sc22/wg14/ (named for N1967 and the C2y list. NOT fetched for those items.)
- Content without a source is the author's own design. This includes the `sv` and UTF-8 API, the tasks, and the test cases.
