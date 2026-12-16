# A Tour of C23: Safe Integers, Bit Utilities and the New Language Features

> **Level:** Intermediate · **Time:** 6-8 hours · **Tested with:** ISO C23 (ISO/IEC 9899:2024); GCC 14.2.0 and Clang 19.1.7 (`-std=c23`), glibc 2.41

## Before you start

- You can write C functions with integer types, pointers, structs and enums.
- You can compile a multi-file C program with a Makefile.
- You know that a signed integer overflow is a bug in C and that an unsigned one wraps around.
- Recap of bit operations: `a & b` keeps bits set in both. `a | b` keeps bits set in either. `a ^ b` keeps bits that differ. `~a` flips all bits. `a << n` and `a >> n` move bits. Shifting by a count that is not smaller than the width of the type is undefined behavior.


## What you will build
You build a small library in four parts: checked integer arithmetic (`safeint`, with `<stdckdint.h>`), bit utilities (`bitutil`, with `<stdbit.h>` and a 24-bit `_BitInt` type), a function that wipes secrets from memory (`secret`), and a banner text that the compiler embeds from a file with `#embed`. One test program checks all of it. The module also shows each major C23 change in working code.


## What you will learn
- Use the C23 keywords and constants: `nullptr`, `constexpr`, `bool`, `true`, `false`, `static_assert`, `alignas`, `alignof`, `thread_local`.
- Infer types with `auto` and `typeof` / `typeof_unqual`.
- Write standard attributes: `[[nodiscard]]`, `[[maybe_unused]]`, `[[deprecated]]`, `[[fallthrough]]`, `[[noreturn]]`.
- Do overflow-checked arithmetic with `ckd_add`, `ckd_sub`, `ckd_mul`.
- Use `<stdbit.h>` for bit counting, rotation helpers and rounding to a power of two.
- Define and use bit-precise integers (`_BitInt`) and enums with a fixed underlying type.
- Embed a file with `#embed`, wipe memory with `memset_explicit`, and mark dead code with `unreachable()`.
- Write code that builds on GCC and Clang, and detect missing features at build time.


### Setup
You need GCC 14 or newer (for `<stdckdint.h>` and `_BitInt`), or Clang 19 or newer. GNU Make. GCC 14 does not have `#embed` (GCC 15 does) and glibc 2.41 does not have `memset_explicit`. The module has a fallback for both, so GCC 14 builds and passes all tests.
```bash
cd project            # or: cd solution
make                  # builds ./demo
make test             # builds and runs tests/test_c23.c
make asan             # tests with AddressSanitizer + UBSan
make CC=clang test    # the same with Clang (this uses #embed)
make clean
```



## 1. The C23 standard and compiler support
- C23 is ISO/IEC 9899:2024. The work draft N3220 is almost identical to the final text. The flag is `-std=c23` (older compilers: `-std=c2x`). GCC 15 and newer use `gnu23` by default.
- GCC 14.2 sets `__STDC_VERSION__` to `202000L` with `-std=c23`. Clang 19 sets `202311L`. Test for `>= 202000L` if you need to detect C23.
- Compiler versions (GCC from https://gcc.gnu.org/projects/c-status.html, Clang from https://clang.llvm.org/c_status.html, both fetched):

| Feature | GCC | Clang |
|---------|-----|-------|
| `nullptr` | 13 | 17 |
| `constexpr` objects | 13 | 19 |
| `typeof`, `typeof_unqual` | 13 | 16 |
| `auto` type inference | 13 | 18 |
| fixed enum underlying type | 13 | 20 (the page says 20; Clang 19 also accepted the syntax in my test) |
| `unreachable()` | 13 | 17 |
| `_BitInt` | 14 (x86-64, AArch64, little-endian) | 15 |
| `<stdckdint.h>` | 14 | 18 |
| `#embed` | 15 | 19 |
| `__VA_OPT__` | 8 | 12 |
| `[[nodiscard]]` | 11 | 9 |
| `<stdbit.h>` | with the C library (glibc 2.39 and newer) | with the C library |
| `memset_explicit` | with the C library (not in glibc 2.41) | with the C library |
- Library features such as `<stdbit.h>`, `memset_explicit`, `free_sized` come from the C library (glibc, musl, macOS libc), not from the compiler. Check the library version.
- Detect features at build time: `__has_include(<stdbit.h>)`, `__has_embed(...)`, `__has_c_attribute(nodiscard)`, `__has_feature` (Clang), or a small compile test in the Makefile (this module does it for `memset_explicit`).
- Source: https://gcc.gnu.org/projects/c-status.html and https://clang.llvm.org/c_status.html (both checked)


## 2. New keywords and removed workarounds
- `bool`, `true`, `false`, `alignas`, `alignof`, `static_assert`, `thread_local`, `typeof`, `typeof_unqual`, `constexpr`, `nullptr` are keywords. You do not need `<stdbool.h>`, `<stdalign.h>`, or `<assert.h>` for them. The old headers still work.
- The old spellings `_Bool`, `_Alignas`, `_Alignof`, `_Static_assert`, `_Thread_local` remain valid.
- `static_assert(cond);` needs no message in C23:
```c
static_assert(sizeof(int) >= 4);
static_assert(sizeof(int_status) == 1, "status must stay one byte");   /* message still allowed */
```
- Other removals and cleanups in C23:
  - Trigraphs (`??=`) are removed.
  - K&R function definitions (`int f(a, b) int a; { }`) are removed.
  - Signed integers must use two's complement. The overflow of signed arithmetic is still undefined behavior.
  - `int f()` means `int f(void)`. You can call it only with no arguments.
  - Variadic functions may omit the named parameter: `int f(...)`. You then cannot use `va_start` with a parameter name (in C23 `va_start(ap)` is allowed).
  - A label may stand before a declaration or at the end of a block: `{ goto end; end: }`.
  - Empty initializer: `int a[8] = {};` and `struct s x = {};` set everything to zero.
- Source: https://en.cppreference.com/w/c/23 (checked); N3220 for the full list (not fetched in this session)


## 3. `nullptr`
```c
int *p = nullptr;
char *q = nullptr;
nullptr_t n = nullptr;     /* type from <stddef.h> */
bool b = nullptr;          /* false */
```
- `nullptr` has the type `nullptr_t`. It converts to every pointer type and to `bool`. It does not convert to an integer type.
- `NULL` may be `0`, `((void *)0)` or `nullptr`. In a variadic call (`printf("%p", NULL)`) a bare `0` can pass an `int` where a pointer is expected. `nullptr` is always a pointer-sized null (convert to `(void *)nullptr` when passing to `%p`).
- Use `nullptr` in all new code. The module code uses it everywhere.
- Source: https://en.cppreference.com/w/c/language/nullptr


## 4. `constexpr`
```c
constexpr uint32_t U24_MAX = 0xFFFFFFu;
constexpr int LIMIT = 4;
int table[LIMIT] = {};          /* LIMIT is a constant expression */
constexpr struct { int w, h; } SIZE = {.w = 80, .h = 24};
```
- A `constexpr` object has a value known at compile time. The initializer must be a constant expression. The object is `const`.
- Use it where C needs a constant: an array size, a `case` label, a `static_assert`, a bit-field width, an enum constant value.
- Difference from `const int N = 4;`: in C a `const` object is not a constant expression (an array `int a[N]` would become a variable length array). Difference from `#define N 4`: a `constexpr` object has a type and a scope, and appears in the debugger.
- C23 has no `constexpr` functions. It only applies to objects.
- The type of a `constexpr` object cannot be a pointer to a function or an object (only `nullptr` is allowed as a pointer value), and floating constants must be exactly representable in the type.
- Source: https://en.cppreference.com/w/c/language/constexpr (not fetched)


## 5. Type inference: `auto`, `typeof`, `typeof_unqual`
```c
auto big = INT32_MAX;            /* int */
auto ratio = 3.5f;               /* float */
auto text = "hello";             /* char * */
auto n = (size_t)10;             /* size_t */

int x = 5;
typeof(x) y = 6;                 /* int */
const int ro = 5;
typeof(ro) a = 5;                /* const int */
typeof_unqual(ro) b = ro;        /* int: qualifiers removed, so b can change */
```
- `auto` infers the type of an object from its initializer. It works only for object definitions with an initializer, not for function parameters or return types. The type is the type of the initializer after the usual conversions (arrays and functions decay to pointers).
- The initializer's type for `auto x = 1;` is `int`. `auto c = 'a';` is `int` too in C (a character constant has type `int`). Write `auto c = (char)'a';` when you need `char`.
- `auto` and macros: a macro can now write a single-evaluation helper without GNU statement expressions only in part. `auto` does not need `typeof` for local copies:
```c
#define SWAP(a, b) do { auto tmp_ = (a); (a) = (b); (b) = tmp_; } while (0)
```
  This loses qualifiers (a `const` object cannot be swapped anyway) and cannot be used for array types.
- `typeof(expr)` and `typeof(type)` give a type. `typeof_unqual` drops `const`, `volatile`, `restrict` and `_Atomic`.
- Use `typeof` to declare a variable of the same type as another, or inside macros. Avoid it where a plain type name is clear.
- Source: https://en.cppreference.com/w/c/language/auto and https://en.cppreference.com/w/c/language/typeof (not fetched)


## 6. Attributes
Standard attribute syntax is `[[name]]`, or `[[name(arguments)]]`. They go before a declaration or after a name, as the standard says.
```c
[[nodiscard]] int_status safe_add_i32(int32_t a, int32_t b, int32_t *out);
[[nodiscard("check the status")]] int open_it(void);
[[maybe_unused]] static int debug_counter;
[[deprecated("use safe_add_i32")]] int old_add(int a, int b);
[[noreturn]] void fatal(const char *message);

switch (kind) {
case 1:
    prepare();
    [[fallthrough]];
case 2:
    run();
    break;
}
```
- `[[nodiscard]]` on a function: the compiler warns when the caller ignores the result. C23 allows an optional string with the reason. It can also stand on a `struct` or `enum` type: then every function that returns that type is `nodiscard`.
- `[[maybe_unused]]` on a variable, parameter, function, label or type: no "unused" warning.
- `[[deprecated]]` on a function or type: a warning at each use, with the optional message.
- `[[fallthrough]];` before a `case` label: marks a deliberate fall through. `-Wimplicit-fallthrough` (in `-Wextra`) stops warning.
- `[[noreturn]]` on a function: the function does not return. It replaces `_Noreturn` (and `<stdnoreturn.h>`, which is deprecated in C23).
- C23 adds `[[unsequenced]]` and `[[reproducible]]` for function types (pure functions). GCC and Clang may not support them yet.
- Vendor attributes use a prefix: `[[gnu::format(printf, 1, 2)]]`, `[[gnu::always_inline]]`. Unknown attributes are ignored (with a warning), but a known name with a wrong form is an error.
- Test for support: `#if __has_c_attribute(nodiscard)`. The value is the date version (for example `202003L`).
- The older GNU syntax `__attribute__((...))` still works in all GNU-compatible compilers.
- Source: https://en.cppreference.com/w/c/language/attributes (not fetched)


## 7. Literals and enums
- Digit separators: `1'000'000`, `0xFFFF'FFFF`, `0b1011'0000`. The apostrophe is ignored. It cannot be first or last. (The old GNU extension is not needed.)
- Binary literals: `0b1010` and `0B1010`. `strtol(text, &end, 0)` and `strtol(text, &end, 2)` accept a `0b` prefix in C23.
- Integer literals of the new bit-precise types: suffix `wb` / `uwb` (section 10).
- Character constants: `u8'a'` has type `char8_t` in C23 (`<uchar.h>`). A plain `'a'` still has type `int` in C.
- Fixed underlying type for enums:
```c
typedef enum : unsigned char {
    INT_OK,
    INT_OVERFLOW,
    INT_DIV_ZERO,
    INT_BAD_ARG,
} int_status;

static_assert(sizeof(int_status) == 1);
```
  Before C23 the compiler chose the type. Now you can say that a status must be one byte, or that a flag set uses `uint32_t`. The constants must fit in the type. With a fixed type, an enum can also hold values that do not fit in `int`.
- A forward declaration needs the type: `enum color : int;`.
- In C a `switch` over an enum with no `default` lets the compiler warn about missing values. Combine with `unreachable()` after the switch to say "no other value is possible" (section 12).
- Source: https://en.cppreference.com/w/c/language/enum (not fetched) and https://en.cppreference.com/w/c/language/integer_constant (not fetched)


## 8. `<stdckdint.h>`: checked integer arithmetic
```c
#include <stdckdint.h>

int32_t result;
if (ckd_add(&result, a, b)) {
    /* overflow: the true sum does not fit in int32_t */
}
```
- `ckd_add(&r, a, b)`, `ckd_sub(&r, a, b)`, `ckd_mul(&r, a, b)` are type-generic macros. They compute the true mathematical result. They store it, converted to the type of `*r`, in `*r`. They return `true` if the stored value is not equal to the true result (overflow or wrap-around), else `false`.
- The three operands can have different integer types. The result type is the type that `r` points to. This is how to compute `size_t = int * int` without a cast.
- On overflow they still store the wrapped value. Do not read it as a good value. This module's functions write `*out` only on success.
- Allowed types: all integer types except `bool`, plain `char`, enumerated types, and bit-precise (`_BitInt`) types. Source: N3220 clause 7.20.
- Signed overflow with `+` is undefined behavior. `ckd_add` is defined for all inputs. It compiles to an add plus a flag check (`jo`, `jc`).
- Use it for: sizes before `malloc` (`ckd_mul(&bytes, count, elem)`), parsing numbers, loops that add user input, time arithmetic.
- Division is not covered: `INT_MIN / -1` overflows and `x / 0` is undefined. Check both before dividing, as `safe_div_i32` does.
- Source: https://en.cppreference.com/w/c/numeric/ckd_arithmetic (the C23 listing at https://en.cppreference.com/w/c/23 was fetched: `ckd_add`, `ckd_sub`, `ckd_mul` return `true` on overflow and store the result)


## 9. `<stdbit.h>`: bit utilities
Type-generic macros in `<stdbit.h>`. They take an unsigned integer type (`unsigned char`, `short`, `int`, `long`, `long long`; not `bool`, not plain `char`, and not bit-precise types in C23). Fixed-type versions have suffixes `_uc`, `_us`, `_ui`, `_ul`, `_ull`.

| Macro | Result |
|-------|--------|
| `stdc_count_ones(x)`, `stdc_count_zeros(x)` | number of 1 or 0 bits |
| `stdc_leading_zeros(x)`, `stdc_leading_ones(x)` | count from the top |
| `stdc_trailing_zeros(x)`, `stdc_trailing_ones(x)` | count from the bottom |
| `stdc_first_leading_one(x)` etc. | 1-based index, 0 if none |
| `stdc_has_single_bit(x)` | true if x is a power of two |
| `stdc_bit_width(x)` | bits needed: 0 for 0, 3 for 5 |
| `stdc_bit_floor(x)` | largest power of two not above x (0 for 0) |
| `stdc_bit_ceil(x)` | smallest power of two not below x |
- `stdc_bit_ceil` of a value whose result does not fit in the type is not defined by the standard. Check first. In this test `stdc_bit_ceil(0x80000001u)` returned 0 on glibc 2.41, but do not rely on that. `bits_ceil_pow2` rejects values above `0x80000000`.
- Endianness constants: `__STDC_ENDIAN_LITTLE__`, `__STDC_ENDIAN_BIG__`, `__STDC_ENDIAN_NATIVE__`. Use them in `static_assert` or `#if`.
- Rotate has no standard function in C23. Write `(v << n) | (v >> (32 - n))` and treat `n % 32 == 0` as a special case. GCC and Clang turn the pattern into a rotate instruction.
- Shifts: a shift count equal to or above the type width is undefined. A shift of a negative signed value is a problem. Use unsigned types for bit work. `1 << 31` on `int` is undefined in older C; write `UINT32_C(1) << 31`.
- Extract bits with a mask: `(v >> pos) & ((1u << width) - 1)`. When `width` is 32 the shift `1u << 32` is undefined, so handle 32 as a special case.
- Source: https://en.cppreference.com/w/c/23 (checked; the list of `stdc_*` macros) and /usr/include/stdbit.h of glibc 2.41 (checked)


## 10. `_BitInt(N)`: bit-precise integers
```c
typedef unsigned _BitInt(24) u24;
u24 a = 0xFFFFFFuwb;       /* uwb: unsigned _BitInt literal */
u24 b = 1uwb;
u24 c = a + b;             /* 0: wraps at 24 bits */
_BitInt(7) s = 63wb;       /* signed, 7 bits */
```
- `_BitInt(N)` is a signed integer type of exactly N bits (N at least 1 for unsigned, at least 2 for signed). `unsigned _BitInt(N)` is unsigned. The maximum is `BITINT_MAXWIDTH` from `<limits.h>` (GCC 14 on x86-64 reports 65535, Clang 19 reports 8388608).
- No integer promotion: arithmetic on `u24` stays 24 bits wide. `a + b` wraps modulo 2^24. For ordinary `unsigned short`, arithmetic promotes to `int`.
- The storage size can be larger than N bits (`sizeof(u24)` is 4). Padding bits are not part of the value.
- Mixed operands: the narrower type converts to the wider one. A `_BitInt` operand with an ordinary integer uses the rank rules of N3220. Test with `static_assert` and `typeof` if unsure.
- Suffixes: `wb` (signed) and `uwb` (unsigned). `0b101wb`.
- Printing: there is no standard format for `_BitInt` in C23 (`%wN` in the library is for `intN_t`). Convert to a wider type first, as `u24_to_u32` does.
- Use cases: odd-width fields (hardware, protocols), FPGA and HLS tools, large fixed-width numbers (cryptography) without a library.
- Not all targets support it. GCC 14 supports x86-64 and AArch64 (little-endian). Test with `#ifdef BITINT_MAXWIDTH`.
- `ckd_*` macros do not accept `_BitInt` types (N3220 clause 7.20). For the `stdc_*` macros and `_BitInt`, test your compiler (not confirmed). For checked arithmetic on `u24`, widen to `uint32_t` and test the range, as `u24_add_checked` does.
- Source: https://gcc.gnu.org/projects/c-status.html (checked: GCC 14) and https://clang.llvm.org/c_status.html (checked: Clang 15)


## 11. `#embed`
```c
static const unsigned char BANNER[] = {
#embed "data/banner.txt"
};
```
- `#embed "file"` expands to a comma-separated list of the bytes of the file, as integer constants. The compiler reads the file directly. This is much faster than a generated 10 MB array in source code and needs no tool like `xxd -i`.
- Parameters: `limit(n)` (use at most n bytes), `prefix(tokens)` and `suffix(tokens)` (put tokens before and after the list if the file is not empty), `if_empty(tokens)` (use these tokens for an empty file).
```c
static const unsigned char TEXT[] = {
#embed "data/banner.txt" suffix(, 0)    /* adds a zero byte: a C string */
};
```
- The `__has_embed("file")` test in `#if` gives `__STDC_EMBED_FOUND__`, `__STDC_EMBED_EMPTY__` or `__STDC_EMBED_NOT_FOUND__`. It is available only if the compiler knows `#embed`. Guard it with `#ifdef __has_embed` first, as `banner.c` does: GCC 14 has no `__has_embed`, and a bare `#if __has_embed(...)` is a syntax error there.
- The resource is found like `#include "..."`: first relative to the current source file, then in the include path (`-I`). Add `-I` or `--embed-dir` options if needed (compiler specific).
- Binary data in the program image means a larger executable. A constant array is placed in read-only data.
- Check in this module: Clang 19 builds `banner.c` with `#embed` (the demo prints `#embed`), GCC 14 uses the literal.
- Source: https://en.cppreference.com/w/c/preprocessor/embed (not fetched); support from https://gcc.gnu.org/projects/c-status.html (GCC 15) and https://clang.llvm.org/c_status.html (Clang 19), both checked.


## 12. `unreachable()`
```c
const char *int_status_text(int_status status)
{
    switch (status) {
    case INT_OK:       return "ok";
    case INT_OVERFLOW: return "overflow";
    case INT_DIV_ZERO: return "division by zero";
    case INT_BAD_ARG:  return "bad argument";
    }
    unreachable();
}
```
- `unreachable()` (macro in `<stddef.h>`) tells the compiler that execution never reaches this point. If it does, the behavior is undefined. The compiler can remove checks and generate smaller code.
- Use it only for a state that cannot happen when the program is correct. An invalid enum value from outside (for example from a file or a bug) can reach it, so for untrusted input add a `default:` that handles the error.
- In debug builds, an `assert(false)` or `abort()` is safer. A common macro: `#ifdef NDEBUG` use `unreachable()` else `abort()`.
- Source: https://en.cppreference.com/w/c/program/unreachable (not fetched); `unreachable` version table checked in the two status pages.


## 13. `memset_explicit` and secret handling
- `memset(buf, 0, n)` on a buffer that is not read again may be removed by the optimizer (dead store elimination). A password or key stays in memory.
- C23 adds `memset_explicit(void *s, int c, size_t n)` in `<string.h>`. It must write the bytes even when the compiler can prove that they are never read again.
- It is part of the C library. glibc 2.41 does not have it (this module checks with a compile test in the Makefile). Fallbacks: a call through a `volatile` function pointer (the module's choice), `explicit_bzero` (glibc 2.25 and BSD), `memset_s` (optional Annex K), or a compiler barrier `asm volatile("" ::: "memory")` after `memset`.
```c
static void *(*const volatile memset_barrier)(void *, int, size_t) = memset;
memset_barrier(buf, 0, n);
```
- Wiping the buffer does not remove copies in registers, in swap files, or in other buffers. Treat it as one layer of defense.
- Source: https://en.cppreference.com/w/c/string/byte/memset (not fetched). Local check: `memset_explicit` is not declared by glibc 2.41's `string.h` (compile test).


## 14. Other C23 library additions
- `<string.h>`: `memccpy`, `strdup`, `strndup` are standard now.
- `<stdlib.h>`: `free_sized(p, size)` and `free_aligned_sized(p, align, size)`. They let the allocator skip a size lookup. Pass the size you gave to the allocator. Fetched: `free_sized` exists in `<stdlib.h>` (cppreference); not in the local glibc check.
- `<time.h>`: `gmtime_r`, `localtime_r` become standard. `timegm` is added.
- `<math.h>`: new functions (`exp2m1`, `rsqrt`, `compoundn`, ...). Decimal floating types (`_Decimal32/64/128`) are an optional part.
- `<stdio.h>`: `printf("%b", x)` for binary; `%wN` and `%wfN` length modifiers for `intN_t` (support depends on the library).
- `<stdint.h>`: `UINT32_WIDTH`, `INT32_WIDTH` and similar constants, and the `_BitInt` limit `BITINT_MAXWIDTH` in `<limits.h>`.
- `<uchar.h>`: `char8_t`.
- `<stdbool.h>`: only for old code. `bool` is a keyword. The header defines `__bool_true_false_are_defined`.
- Source: https://en.cppreference.com/w/c/23 (checked, lists the items; the list in this section is NOT fully verified item by item)


## 15. Designing the safe integer API
- Return a status (here `int_status`) and write the result through a pointer. A function that returns the value cannot signal an error without a sentinel, and every sentinel is a valid value for some input.
- Write `*out` only on success. The caller then keeps its old value on error.
- `[[nodiscard]]` on each function makes the compiler warn when a caller ignores the status.
- Make the status enum one byte and give a text function (`int_status_text`) for messages.
- Provide checks that C does not give you: division by zero, `INT_MIN / -1`, array byte size `count * size`.
- Keep the arithmetic in one place so you can test it with extreme values: `INT32_MAX`, `INT32_MIN`, `0`, `-1`, `UINT32_MAX`, `SIZE_MAX`.


## 16. Writing portable C23 code today
- Decide the minimum compiler (GCC 13, Clang 18 for most of the language).
- Guard each newer feature with a feature test and a fallback, as this module does for `#embed` and `memset_explicit`.
- Do not use `-std=gnu23` unless you need GNU extensions. Use `-std=c23 -Wpedantic` so that the compiler tells you when you leave the standard.
- Keep a CI job on the oldest compiler you support.


## Coming from another language
- C++: `nullptr`, `constexpr`, `auto`, `typeof` (C++ has `decltype`), `[[nodiscard]]`, `static_assert` and fixed enum types exist in C++ and C23 now has similar forms. They are not identical: C23 `constexpr` has no functions, `auto` has no deduction of function return types.
- Rust: `checked_add` and `overflowing_add` are the same idea as `ckd_add`. `u32::count_ones` and `leading_zeros` are the `stdc_*` macros. `include_bytes!` is `#embed`.
- Java: `Math.addExact` and `checked { }` throw on overflow. `ckd_add` returns a flag.
- Python: integers do not overflow. In C you must check.


## Project tasks
1. `safe_add_i32`, `safe_sub_i32`, `safe_mul_i32` (`TODO(1)` in `safeint.c`). Use `ckd_*`; write `*out` only on success. Tests: results, overflow at both ends, `*out` unchanged on overflow.
2. `safe_div_i32` (`TODO(2)`). Handle division by zero and `INT32_MIN / -1`. Tests: normal, negative, both error cases, and `INT32_MIN / 1`.
3. `safe_sum_u32` and `safe_array_bytes` (`TODO(3)`). Sum with overflow detection; multiply sizes. Tests: normal sum, `nullptr` with count 0 and 3, overflow, the edge value `UINT32_MAX`.
4. `int_status_text` (`TODO(4)`). A `switch` over every status and `unreachable()` after it. Tests: the four texts.
5. Bit helpers (`TODO(5)` in `bitutil.c`). Use `<stdbit.h>` for count, power of two, width, lowest set bit; write `bits_extract` and `bits_rotl` with care about shift counts. Tests: edge values 0 and `UINT32_MAX`, rotation by 0, 32 and 36, extraction at the top and with width 32.
6. 24-bit integers (`TODO(6)`). Implement the four `u24_*` functions with `_BitInt(24)`. Tests: range check, wrap-around addition, checked addition.
7. `secret_wipe` (`TODO(7)` in `secret.c`). Use `memset_explicit` if the Makefile sets `HAVE_MEMSET_EXPLICIT`, else the `volatile` pointer. Tests: the buffer is zero afterwards (the test cannot check that a compiler would not remove the call; read the assembly of an optimized build for that).
8. Banner (`TODO(8)` in `banner.c`). Use `#embed` when `__has_embed` exists, else a string literal. Tests: the length is 9 and the bytes are `C23 tour\n`. Run once with `make CC=clang test` to use `#embed`.


## Run the tests
```bash
cd solution
make test              # expect: 77 passed, 0 failed
make asan              # expect: 77 passed, 0 failed
make CC=clang test     # expect: 77 passed, 0 failed (this build uses #embed)
```
In `project/`, `make test` fails until you finish the tasks (`9 passed, 68 failed`).


## Common mistakes
- You use the value that `ckd_add` stored after it returned `true`.
- You shift by 32 or more (`1u << 32`) or shift a negative value.
- You call `stdc_bit_ceil` without checking the range.
- You use `unreachable()` for a case that bad input can reach.
- You test `__has_embed` without `#ifdef __has_embed` and GCC 14 stops with a syntax error.
- You assume `memset_explicit` exists because the compiler is C23.
- You use `auto` where the type is not clear from the right side, and the code becomes hard to read.
- You compare a `u24` result with a plain `int` and do not think about the promotion rules.


## Going further
- Add `safe_parse_i32(const char *text, int32_t *out)` that uses `strtol` and `ckd_*`, and test the boundaries `"2147483647"` and `"2147483648"`.
- Write `bits_reverse(uint32_t)` and `bits_parity(uint32_t)`; compare with `__builtin_bitreverse32` on Clang.
- Embed a binary file (a small PNG) with `#embed ... limit(64)` and print the first bytes. Use Clang.
- Add a `saturating_add_i32` that returns `INT32_MAX` or `INT32_MIN` on overflow, using the sign of an operand.
- Build with `-std=c17` and list every error. Which C23 features does the compiler complain about first?


## Verification status
Run on 2026-12-14 with GCC 14.2.0, Clang 19.1.7, glibc 2.41, Debian 13:
- `cd solution && make test`: `77 passed, 0 failed`; no warnings with `-std=c23 -Wall -Wextra -Wpedantic`.
- `cd solution && make asan`: `77 passed, 0 failed`; no sanitizer report.
- `cd solution && make CC=clang test` and `make CC=clang asan`: `77 passed, 0 failed`; no warnings. `make CC=clang demo && ./demo` prints `banner (9 bytes, #embed)`. With GCC the demo prints `literal`.
- `cd project && make test` and `make asan`: build; tests fail as designed (`9 passed, 68 failed`).
- `diff -r solution/tests project/tests`: identical.
- Local facts checked by compile tests: `stdc_bit_ceil(0x80000001u)` is 0 on glibc 2.41 (not guaranteed); `sizeof(unsigned _BitInt(24))` is 4; `BITINT_MAXWIDTH` is 65535 on GCC 14 and 8388608 on Clang 19; `memset_explicit` is NOT declared in glibc 2.41; GCC 14 has no `__has_embed`.
- NOT RUN: GCC 15 (it would use `#embed`), glibc with `memset_explicit` (the `memset_explicit` branch is untested), a non-x86 target.
- NOT CHECKED against a source: the list of types that `ckd_*` accepts, the `%wN` formats, `[[unsequenced]]` and `[[reproducible]]` support, the `constexpr` pointer restriction, the C23 `va_start` change, the `strtol` `0b` prefix, `gmtime_r` and `timegm` in C23, the removal of K&R definitions.


## Sources
Checked with WebFetch on 2026-12-14:
- https://gcc.gnu.org/projects/c-status.html: GCC versions of `nullptr`, `constexpr`, `typeof`, `auto`, `#embed`, `_BitInt`, `stdckdint.h`, `__VA_OPT__`, fixed enum types, `unreachable`, `[[nodiscard]]`; GCC 15 default is `gnu23`.
- https://clang.llvm.org/c_status.html: Clang versions of the same features (`nullptr` 17, `constexpr` 19, `typeof` 16, `auto` 18, `#embed` 19, `_BitInt` 15, enum fixed type 20, `__VA_OPT__` 12, `stdckdint.h` 18, `unreachable` 17).
- https://en.cppreference.com/w/c/23: C23 feature list and the signatures of `ckd_*`, `stdc_*`, `memset_explicit`, `unreachable`, `#embed`, `__VA_OPT__`.
- https://en.cppreference.com/w/c/memory/free_sized: `free_sized` in `<stdlib.h>`.
Checked by running code (GCC 14.2, Clang 19.1, glibc 2.41): the facts in the Verification section.
Listed, not fetched (treat as unchecked):
- https://en.cppreference.com/w/c/language/nullptr
- https://en.cppreference.com/w/c/language/constexpr
- https://en.cppreference.com/w/c/language/auto
- https://en.cppreference.com/w/c/language/typeof
- https://en.cppreference.com/w/c/language/attributes
- https://en.cppreference.com/w/c/language/enum
- https://en.cppreference.com/w/c/numeric/ckd_arithmetic
- https://en.cppreference.com/w/c/preprocessor/embed
- https://en.cppreference.com/w/c/program/unreachable
- https://en.cppreference.com/w/c/string/byte/memset
- https://www.open-std.org/jtc1/sc22/wg14/www/docs/n3220.pdf
My own design: the library API, the 24-bit integer helpers, the fallback approach, the tests.

Content without a source is the author's own design.
