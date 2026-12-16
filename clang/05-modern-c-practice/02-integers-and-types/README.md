# Integers, Types, and Floating Point in Modern C

> **Level:** Intermediate · **Time:** 4-5 hours · **Tested with:** ISO C23; gcc 14.2 and clang 19 (`-std=c23`); glibc 2.41 for `<stdbit.h>`

## What you will build

You build a small library of checked math helpers. The helpers include:

- checked addition and multiplication,
- a safe array allocator,
- a correct comparison of signed and unsigned values,
- bit tools,
- a strict decimal parser,
- a 24-bit wrap-around adder,
- two floating-point helpers.

The library uses the C23 headers `<stdckdint.h>` and `<stdbit.h>`. It also uses the C23 type `_BitInt`.

## What you will learn

- Predict the type and the value of an expression with mixed integer types.
- Avoid the signed and unsigned comparison and loop bugs.
- Choose the right type for sizes, differences, pointers, and exact widths.
- Detect overflow with `<stdckdint.h>` and bit properties with `<stdbit.h>`.
- Use `_BitInt(N)` for exact-width integers.
- Compare and sum floating-point values with a known error.

## Before you start

Prerequisites (skills):

- You can write and call a C function with integer and pointer parameters.
- You know the basic types `int`, `char`, `double`, and what `sizeof` returns.
- You can read a `Makefile` with the targets `all`, `test`, and `clean`.
- You know what a bit and a hexadecimal number are.

Setup:

1. Install the tools. You need `gcc` 14 or newer, or `clang` 18 or newer. You also need `make`. You need a C library with `<stdbit.h>`. Use glibc 2.39 or newer.
2. Run these commands in the `solution` folder or the `project` folder.

```sh
cd solution          # or: cd project
make test            # builds with UBSan and runs the 8 tests
make asan            # AddressSanitizer and UBSan
make clean
```

3. To use another compiler, run `make test CC=clang`.

## 1. The standard integer types

C has these integer types: `bool`, `char`, `signed char`, `unsigned char`, `short`, `int`, `long`, `long long`, and the unsigned forms. The standard fixes only the minimum ranges (5.2.4.2.1, `<limits.h>`):

| Type | Minimum width |
|---|---|
| `char` | 8 bits (`CHAR_BIT`) |
| `short` | 16 bits |
| `int` | 16 bits |
| `long` | 32 bits |
| `long long` | 64 bits |

The order `sizeof(char) <= sizeof(short) <= sizeof(int) <= sizeof(long) <= sizeof(long long)` holds. The real sizes depend on the data model of the platform:

- LP64 (Linux, macOS, 64-bit): `int` 32, `long` 64, pointer 64.
- LLP64 (Windows 64-bit): `int` 32, `long` 32, pointer 64.
- ILP32 (32-bit systems): `int`, `long`, and pointer are all 32.

Source: https://en.cppreference.com/w/c/language/arithmetic_types

C23 requires two's complement for all signed integer types. Before C23, one's complement and sign-and-magnitude were allowed. C23 also made `bool`, `true`, and `false` keywords.

```c
#include <limits.h>
#include <stdio.h>

int main(void)
{
    printf("int: %d..%d\n", INT_MIN, INT_MAX);
    printf("bits in char: %d\n", CHAR_BIT);
    printf("long: %zu bytes\n", sizeof(long));
    return 0;
}
```

Plain `char` can be signed or unsigned. The implementation decides. Use `unsigned char` for bytes. Use `char` only for text. `(char)200` is `-56` on x86 gcc, where `char` is signed.

C23 also adds the `_WIDTH` macros (`INT_WIDTH`, `UINT_WIDTH`, `LONG_WIDTH`, and so on) in `<limits.h>`. It also adds `BITINT_MAXWIDTH`.

## 2. Integer constants and literals

- Suffixes: `u`, `l`, `ll`, and their combinations. `1u << 31` is `unsigned`. `1 << 31` is a signed shift. Do not write it.
- C23 adds binary constants `0b1010` and digit separators `1'000'000`.
- C23 adds the suffixes `wb` and `uwb` for `_BitInt` constants: `5wb`, `5uwb`.
- A decimal constant without a suffix has the first type that can hold it, from `int`, `long`, and `long long`. An octal or hexadecimal constant can also take an unsigned type.
- A leading zero means octal: `010` is 8.

```c
int million = 1'000'000;
int mask = 0b1010'1010;     /* 170 */
```

## 3. Integer promotions

Before an arithmetic operation, an operand with a lower rank than `int` is converted. If `int` holds all values of the type, the operand becomes `int`. Otherwise, the operand becomes `unsigned int`. (6.3.1.1 paragraph 2, "Boolean, characters, and integers".)

So `unsigned char` and `short` values become `int` in expressions.

```c
unsigned char c = 200;
int r = c << 1;          /* c becomes int, r is 400, not 144 */
```

The type of `c + c` is `int` (`sizeof` is 4). The type of `sizeof(c)` is 1.

Pitfall: `uint8_t a = 0xFF; ~a` is `int` `-256`, not `0`. Cast the result back: `(uint8_t)~a`.

Pitfall: `uint16_t x = 0xFFFF; x * x` is `int * int`. On a 32-bit `int`, it overflows. This is UB. Cast to `uint32_t` first.

## 4. Usual arithmetic conversions

For a binary operator with two arithmetic operands, the compiler brings both operands to a common type (6.3.1.8):

1. If one operand is a floating type, the other operand becomes the floating type with the higher rank.
2. Otherwise, do the integer promotions on both operands. Then apply these rules:
   - If the types are the same, you are done.
   - If both types are signed, or both are unsigned, the lower rank converts to the higher rank.
   - If the unsigned operand has a rank that is greater than or equal to the signed operand, the signed operand converts to the unsigned type.
   - If the signed type can hold all values of the unsigned type, the unsigned operand converts to the signed type.
   - Otherwise, both operands convert to the unsigned type of the signed operand.

The result of the sign rule: `-1 < 1u` is **false**, because `-1` becomes `UINT_MAX`.

```c
int a = -1;
unsigned b = 1;
if (a < b) {            /* false: a becomes 4294967295 */
    /* not reached */
}
```

These warnings find these bugs: `-Wsign-compare` (in `-Wextra` for C), `-Wsign-conversion`, and `-Wconversion`.

A correct comparison of an `int` and an `unsigned` (task 3):

```c
int cmp_int_unsigned(int a, unsigned b)
{
    if (a < 0) {
        return -1;
    }
    unsigned ua = (unsigned)a;
    return (ua > b) - (ua < b);
}
```

## 5. Conversions

- To an unsigned type: the value is reduced modulo 2^N. This is defined. `(unsigned)-1` is `UINT_MAX`.
- To a signed type, when the value does not fit: the result is implementation-defined, or the implementation raises a signal. gcc and clang wrap. Do not rely on this.
- Floating to integer: the value is truncated toward zero. If the value does not fit, the behavior is UB (6.3.1.4).
- Integer to floating: the value can be rounded when the type has too few bits. A `float` has 24 bits of precision.
- To `bool`: any non-zero value becomes `true`. `(bool)0.5` is `true`. `(int)0.5` is `0`.

```c
unsigned long l = (unsigned long)-1;   /* ULONG_MAX */
```

## 6. The unsigned loop bug and other size traps

```c
for (size_t i = n - 1; i >= 0; i--) {  /* endless: i >= 0 is always true */
    /* ... */
}
```

Fix: `for (size_t i = n; i-- > 0;) { ... }`.

Other traps:

- `n - 1` with `n == 0` wraps to `SIZE_MAX` for an unsigned `n`.
- `if (len < sizeof buf)` with a signed `len`: `len` converts to `size_t`. A negative `len` becomes a very large value.
- `abs()` and `-x` overflow for `INT_MIN`.
- `strlen(s) - strlen(t) < 0` is never true.

## 7. size_t, ptrdiff_t, and related types

- `size_t`: unsigned. It is the result of `sizeof`. Use it for object sizes and array indices. Print it with `%zu`.
- `ptrdiff_t`: signed. It is the result of subtracting two pointers into one array. Print it with `%td`.
- `ssize_t`: a POSIX type, not an ISO C type.
- `intptr_t` and `uintptr_t`: optional types. They can hold a `void *` and give it back. Use them for tagged pointers and alignment checks. Do not use them for arithmetic on object addresses.
- `intmax_t` and `uintmax_t`: the widest types. Since C23, they are not bit-precise types. So `_BitInt(128)` does not change `intmax_t`.
- `max_align_t`: the alignment of the strictest fundamental type.
- `wchar_t`, `char8_t`, `char16_t`, `char32_t`: character types. See the strings topic of the course.

```c
#include <stddef.h>
#include <stdio.h>

int main(void)
{
    int a[10];
    ptrdiff_t d = &a[7] - &a[2];       /* 5 */
    printf("%td %zu\n", d, sizeof a);
    return 0;
}
```

A rule for allocation: compute `count * size` with overflow checks (see section 11). `calloc(count, size)` does this check for you.

## 8. Fixed-width types and `<inttypes.h>`

`<stdint.h>` defines `intN_t` and `uintN_t` for exact widths. These types are optional. A platform with 8, 16, 32, and 64 bit two's complement types must define them. `int_leastN_t` is the smallest type with at least N bits. `int_fastN_t` is a fast type with at least N bits. On glibc x86-64, `int_fast16_t` is 64 bits wide. Source: https://en.cppreference.com/w/c/types/integer

Rules of thumb:

- Use `uint8_t`, `uint16_t`, `uint32_t`, and `uint64_t` for file formats, protocols, and hardware.
- Use `int` and `unsigned` for small loop counters and local values.
- Use `size_t` for sizes and counts of objects in memory.
- Use `int_least` and `int_fast` types only when you have a measured reason.

Printing:

```c
#include <inttypes.h>
#include <stdio.h>

int main(void)
{
    int64_t v = INT64_MAX;
    printf("%" PRId64 "\n", v);
    printf("%" PRIu8 "\n", (uint8_t)300);   /* 44 */
    return 0;
}
```

Constants: `UINT32_C(1)` and `INT64_C(-5)`. The macros `INT32_MAX` and `UINT64_MAX` are in `<stdint.h>`. C23 also adds `INT32_WIDTH` there.

## 9. The `enum` with a fixed type (C23)

C23 lets you write the underlying type of an `enum`:

```c
enum color : unsigned char { RED, GREEN, BLUE };
/* sizeof(enum color) == 1 */
```

Without the colon, the type is implementation-defined. Before C23, the enumeration constants always had type `int`.

## 10. Bit-precise integers: `_BitInt(N)` (C23)

`_BitInt(N)` is an integer type with exactly N value bits. For signed types, the sign bit comes in addition to the N value bits. `N` is a constant expression. For unsigned types, `N` is at least 1. For signed types, `N` is at least 2. The maximum is `BITINT_MAXWIDTH` in `<limits.h>`. gcc 14.2 on x86-64 reports `__BITINT_MAXWIDTH__` as 65535.

Facts:

- The integer promotions do **not** apply to bit-precise integers. `unsigned _BitInt(7) + unsigned _BitInt(7)` stays a 7-bit type.
- Unsigned `_BitInt` arithmetic wraps modulo 2^N. Signed overflow is UB, as with `int`.
- Constants use the suffix `wb` or `uwb`: `127uwb`.
- They can be wider than `long long`: `_BitInt(128)` is an example.
- The standard lists the places where `_BitInt` is not allowed. Read that list before you use `_BitInt` in unusual places.
- Support: gcc 14 (x86-64, IA-32, and little-endian AArch64 only), and clang 15 or newer. Sources: https://gcc.gnu.org/projects/c-status.html and https://clang.llvm.org/c_status.html

Guard the code with the predefined macro or with `BITINT_MAXWIDTH`:

```c
#include <limits.h>
#include <stdint.h>

#if defined(BITINT_MAXWIDTH) && BITINT_MAXWIDTH >= 24
uint32_t add_u24_wrap(uint32_t a, uint32_t b)
{
    unsigned _BitInt(24) x = (unsigned _BitInt(24))a;
    unsigned _BitInt(24) y = (unsigned _BitInt(24))b;
    unsigned _BitInt(24) sum = x + y;
    return (uint32_t)sum;
}
#endif
```

In the base C23 text, `printf` has no format for `_BitInt` widths that are wider than the largest standard type. C23 adds the `%wN` and `%wfN` length modifiers for the fixed-width types, not for `_BitInt`. Cast to a standard type to print the value. Check the `printf` rules in the standard (7.23.6.1) before you rely on `%w`.

Use `_BitInt` for protocol fields. Use it for hardware registers that are not 8, 16, 32, or 64 bits wide. Use it in code that must wrap at an exact width.

## 11. Checked arithmetic: `<stdckdint.h>` (C23)

The header has three type-generic macros: `ckd_add(&result, a, b)`, `ckd_sub(&result, a, b)`, and `ckd_mul(&result, a, b)`.

- They compute the mathematical result.
- They store the result in `*result`. If the result does not fit, the stored value is wrapped.
- They return `true` if the result does **not** fit (overflow). Otherwise, they return `false`.
- The three operands can have different integer types. The operands cannot be `bool`, `char`, or bit-precise types.

Support: gcc 14 and clang 18. Sources: https://gcc.gnu.org/projects/c-status.html and https://clang.llvm.org/c_status.html

```c
#include <stdckdint.h>
#include <stdbool.h>
#include <stdint.h>

bool add_i32(int32_t a, int32_t b, int32_t *result)
{
    return !ckd_add(result, a, b);
}
```

Overflow-safe allocation size:

```c
#include <stdckdint.h>
#include <stdlib.h>

void *alloc_array(size_t count, size_t elem_size)
{
    size_t total;
    if (ckd_mul(&total, count, elem_size)) {
        return nullptr;
    }
    return calloc(count, elem_size);
}
```

Parsing a decimal number digit by digit, with checks (task 5):

```c
uint32_t value = 0;
for (; *s != '\0'; s++) {
    if (*s < '0' || *s > '9') {
        return false;
    }
    if (ckd_mul(&value, value, UINT32_C(10)) ||
        ckd_add(&value, value, (uint32_t)(*s - '0'))) {
        return false;
    }
}
```

Do not use `atoi`. It does not report errors. The function `strtoul` needs checks of `errno`, `endptr`, leading spaces, and a leading minus sign. It accepts `-1` and gives `ULONG_MAX`.

## 12. Bit utilities: `<stdbit.h>` (C23)

The header has type-generic macros for unsigned integer types (7.18 in C23). The names all start with `stdc_`:

| Macro | Result |
|---|---|
| `stdc_leading_zeros(x)`, `stdc_leading_ones(x)` | count from the top |
| `stdc_trailing_zeros(x)`, `stdc_trailing_ones(x)` | count from the bottom |
| `stdc_first_leading_one(x)` and the other `first_` forms | 1-based index, or 0 when none |
| `stdc_count_ones(x)`, `stdc_count_zeros(x)` | population count |
| `stdc_has_single_bit(x)` | `true` for a power of two |
| `stdc_bit_width(x)` | bits needed; 0 for 0 |
| `stdc_bit_floor(x)` | largest power of two not above x; 0 for 0 |
| `stdc_bit_ceil(x)` | smallest power of two not below x; undefined if the result does not fit |

The macros `__STDC_ENDIAN_LITTLE__`, `__STDC_ENDIAN_BIG__`, and `__STDC_ENDIAN_NATIVE__` give the byte order at compile time. Source: https://en.cppreference.com/w/c/numeric/bit_manip

```c
#include <stdbit.h>
#include <stdint.h>

uint32_t next_pow2_u32(uint32_t x)
{
    if (x > (UINT32_C(1) << 31)) {
        return 0;               /* 2^32 does not fit */
    }
    return stdc_bit_ceil(x);
}

unsigned floor_log2_u32(uint32_t x)
{
    return x == 0 ? 0 : stdc_bit_width(x) - 1;
}
```

The macros need a standard unsigned integer type. They do not accept `char`, `bool`, or `_BitInt`. Cast signed values to an unsigned type first. The `glibc` library provides this header from version 2.39. Before C23, use compiler built-in functions such as `__builtin_popcount`. Wrap them in your own functions.

Pitfall: `1 << n` for `n = 31` on `int` is a signed shift. Write `UINT32_C(1) << n` instead.

## 13. Endianness and byte access

The byte order is implementation-defined. Do not cast a `uint8_t *` to a `uint32_t *`. That causes aliasing and alignment problems. Build the value from bytes:

```c
uint32_t v = (uint32_t)b[0] | (uint32_t)b[1] << 8 |
             (uint32_t)b[2] << 16 | (uint32_t)b[3] << 24;   /* little-endian wire format */
```

Use `__STDC_ENDIAN_NATIVE__` only when you really need the host byte order.

## 14. Floating-point types

C has `float`, `double`, and `long double`. If `__STDC_IEC_60559_BFP__` is defined, these types follow IEC 60559 (IEEE 754). `float` is binary32, and `double` is binary64. On x86-64 Linux, `long double` is the x87 80-bit format. gcc 14 defines `__STDC_IEC_60559_BFP__` as `201404L`. Source: https://en.cppreference.com/w/c/language/arithmetic_types

Facts:

- A `double` has 53 bits of precision. This is about 15 to 17 decimal digits.
- `0.1` has no exact binary form. So `0.1 + 0.2 != 0.3`.
- Special values: `INFINITY`, `-INFINITY`, `NAN`, and negative zero. `-0.0 == 0.0` is true.
- `NAN != NAN`. The only reliable NaN test is `isnan(x)` from `<math.h>`.
- Do not compare floating-point values with `==`. The exception is an exact case, such as a test of a stored constant.
- Division of a floating-point value by zero is defined under Annex F. The result is infinity or NaN.
- Conversion of an out-of-range floating-point value to an integer is UB.

`FLT_EVAL_METHOD` (in `<float.h>`) shows whether the compiler evaluates expressions in a wider type. On x86-64 with SSE, it is `0`. Each operation uses its own type. On old 32-bit x87 code, it is `2`. Intermediate results are held in extended precision. The same source can give different results. Assignments, casts, and `return` force the declared type.

```c
#include <float.h>
#include <stdio.h>

int main(void)
{
    printf("FLT_EVAL_METHOD=%d DBL_DIG=%d DBL_EPSILON=%g\n", FLT_EVAL_METHOD, DBL_DIG, DBL_EPSILON);
    return 0;
}
```

Output on this machine (gcc 14.2, x86-64): `FLT_EVAL_METHOD=0`.

## 15. Comparing floating-point values

Use a relative tolerance for most values. Use an absolute tolerance near zero. Handle `NaN` and infinity first.

```c
#include <math.h>
#include <stdbool.h>

bool nearly_equal(double a, double b, double rel_tol)
{
    if (a == b) {
        return true;
    }
    if (isnan(a) || isnan(b) || isinf(a) || isinf(b)) {
        return false;
    }
    double scale = fmax(fabs(a), fabs(b));
    return fabs(a - b) <= rel_tol * scale;
}
```

The first test makes equal infinities equal. For values near zero, add an absolute tolerance. An example is `fabs(a - b) <= fmax(abs_tol, rel_tol * scale)`.

For exact money values, use integers (cents) or the decimal types of section 17.

## 16. Summation error and Kahan summation

Adding many values loses low-order bits. The error grows with the count. Compensated summation (Kahan) keeps the lost part in a second variable:

```c
double sum_kahan(const double *v, size_t n)
{
    double sum = 0.0;
    double comp = 0.0;
    for (size_t i = 0; i < n; i++) {
        double y = v[i] - comp;
        double t = sum + y;
        comp = (t - sum) - y;
        sum = t;
    }
    return sum;
}
```

Ten additions of `0.1` give `0.9999999999999999` with a naive loop. With Kahan summation, they give `1.0`. The tests check this.

Do not build this code with `-ffast-math` or `-Ofast`. The compiler can simplify `(t - sum) - y` to zero. Source of the flag rules: https://gcc.gnu.org/onlinedocs/gcc/Optimize-Options.html (NOT fetched in this module).

## 17. Decimal floating types (optional)

C23 adds `_Decimal32`, `_Decimal64`, and `_Decimal128`. These are IEEE 754 decimal formats. Constants use the suffixes `df`, `dd`, and `dl`. An implementation that supports them defines `__STDC_IEC_60559_DFP__`. Source: https://en.cppreference.com/w/c/language/arithmetic_types

State on this machine:

- gcc 14.2 (x86-64) accepts `_Decimal64` and `0.1DD`. It does **not** define `__STDC_IEC_60559_DFP__`. Ten additions of `0.1DD` equal `1.0DD`.
- clang 19.1.7 rejects the type with the message "GNU decimal type extension not supported".

So decimal floating types are not portable. Guard the use with `#ifdef __STDC_IEC_60559_DFP__`, and provide a fallback. Or use integers for money.

## 18. `bool`

In C23, `bool`, `true`, and `false` are keywords. `<stdbool.h>` is not needed. The header remains for compatibility. The type is `_Bool`, which is also a keyword. A conversion to `bool` gives `true` for any non-zero value. So `(bool)256` is `true`, but `(uint8_t)256` is `0`.

Do not store a value other than 0 or 1 in a `bool`. Do not do this with `memcpy` or through an `unsigned char *`. Reading that value back is UB.

## 19. `constexpr`, `auto`, and `typeof` (C23)

- `constexpr int N = 4;` defines a named constant that is a constant expression. You can use it as an array size without a VLA. gcc 13 and clang 19 support it.
- `auto x = 3.0f;` deduces the type from the initializer. It works only for object definitions. gcc 13 and clang 18 support it.
- `typeof(x)` and `typeof_unqual(x)` name the type of an expression. gcc 13 and clang 16 support them.

```c
constexpr int N = 4;
int arr[N];
auto x = 3.0f;
typeof(x) y = x * 2;
```

Use `auto` only where the type is clear from the right side. Do not use `auto` to hide a signedness bug.

## 20. A checklist for integer code

1. Pick one type for each quantity: size, index, byte, or protocol field.
2. Compile with `-Wall -Wextra -Wpedantic -Wconversion -Wsign-conversion`. Read the warnings.
3. Make the check before the operation.
4. Use `ckd_*` for any arithmetic on values from outside the program.
5. Test the edge values: 0, 1, `MAX`, `MAX - 1`, `MIN`, and `-1`.
6. Run the tests with `-fsanitize=undefined`. With clang, also run `-fsanitize=integer`. These find unsigned wrap-around that you did not intend.

## Coming from another language

- Java: `int` is always 32 bits, and `byte` is a value type. In C, the size of `int` depends on the platform, and `char` can be signed.
- Python: integers have no limit. In C, every integer has a width and a wrap rule.
- JavaScript: there is one number type (`double`). C has many integer types, and the conversions between them are silent.

## Project tasks

Work in `project/src/cmath.c`. Each task has a `TODO(n)` comment. All functions compile already. They return a placeholder, so the tests fail.

1. **add_i32**. Goal: return `true` and store the sum when the sum fits in 32 bits. Otherwise, return `false`. Hint: `ckd_add`. Test: `INT32_MAX + 1` and `INT32_MIN + -1` fail. Small sums pass.
2. **mul_size and alloc_array**. Goal: a checked `size_t` multiplication, and an allocator that returns zeroed memory or `nullptr` on overflow. Hint: `ckd_mul`, then `calloc`. Test: `SIZE_MAX * 2` fails. `alloc_array(10, 4)` returns zeroed memory. `alloc_array(SIZE_MAX / 2, 4)` returns `nullptr`.
3. **cmp_int_unsigned**. Goal: return -1, 0, or 1 by the mathematical order. Hint: a negative `int` is always smaller. Test: `-1` against `1u`, `INT_MIN` against `0u`, and `INT_MAX` against `UINT_MAX`.
4. **Bit tools** (`is_pow2_u32`, `next_pow2_u32`, `floor_log2_u32`, `popcount_u64`). Goal: use `<stdbit.h>`. Hint: guard `stdc_bit_ceil` against values above 2^31. Test: 0, 1, 5, 8, 1000, `0x80000001u`, and all-ones.
5. **parse_u32**. Goal: parse decimal digits only into `uint32_t`. Reject a sign, a space, empty text, letters, and overflow. Hint: `ckd_mul` and `ckd_add`. Test: `"4294967295"` passes. `"4294967296"` fails.
6. **add_u24_wrap**. Goal: add two values modulo 2^24 with `unsigned _BitInt(24)`. Hint: cast both inputs to the 24-bit type first. Test: `0xFFFFFF + 1 == 0`, and `0x1000005 + 1 == 6`. The high bits are dropped by the cast.
7. **nearly_equal**. Goal: a relative comparison. NaN is never equal to any value. Equal infinities are equal. Hint: use `isnan`, `isinf`, `fabs`, and `fmax`. Test: `0.1 + 0.2` against `0.3`, `1e12` against `1e12 + 1`, NaN, and infinity.
8. **sum_kahan**. Goal: a compensated sum. Hint: keep a `comp` variable. Test: ten times `0.1` is exactly `1.0`. An empty array gives `0.0`.

## Run the tests

```sh
cd solution && make test
```

Expected result for `solution/`: `8 passed, 0 failed`. For `project/` at the start: `0 passed, 8 failed`. The tests run with UBSan and stop at the first undefined behavior.

## Common mistakes

- You compare a signed value and an unsigned value, and you trust the result.
- You write `for (size_t i = n - 1; i >= 0; i--)`.
- You multiply two `int` values to get a `size_t`, and you overflow before the conversion. Write `(size_t)a * b`, or use `ckd_mul`.
- You compare doubles with `==`.
- You call `stdc_bit_ceil` with a value above half of the type range.
- You use `atoi` or `strtoul` without checks.
- You assume `long` is 64 bits. It is 32 bits on 64-bit Windows.

## Going further

- Write `cmp_i64_u64` and test it at the edges.
- Write a function that reads a big-endian `uint32_t` from bytes. Test it with `__STDC_ENDIAN_NATIVE__`.
- Compile `tests/test_main.c` with `-fsanitize=integer` (clang). Read the reports on unsigned wrap.
- Write `nearly_equal` with an absolute and a relative tolerance. Compare it to the units-in-the-last-place method.

## Verification status

- `make test` in `solution/` with gcc 14.2.0 (UBSan): `8 passed, 0 failed`, no warnings with `-Wall -Wextra -Wpedantic`. PASSED.
- `make asan` in `solution/` with gcc 14.2.0: `8 passed, 0 failed`. PASSED.
- `make test CC=clang` in `solution/` with clang 19.1.7: `8 passed, 0 failed`. PASSED.
- `make test` in `project/` with gcc 14.2.0: `0 passed, 8 failed`. As expected.
- Snippet check with gcc 14.2.0 `-std=c23 -Wall -Wextra -Wpedantic`: `-1 < 1u` prints 0. `200u << 1` prints 400. `sizeof(_BitInt(128))` is 16. `enum : unsigned char` has size 1. `ckd_mul(&int, 100000, 100000)` returns 1. `(bool)0.5` is 1. PASSED.
- `_Decimal64` check: gcc 14.2.0 accepts it and does not define `__STDC_IEC_60559_DFP__`. clang 19.1.7 rejects it. Observed.
- NOT RUN: tests on a 32-bit target, on Windows (LLP64), and with `FLT_EVAL_METHOD` 2 (needs `-m32 -mfpmath=387`).
- C23 clause numbers cited from memory of C17 and C23. NOT CHECKED against N3220.
- The `_BitInt` limit list in section 10 is not complete. NOT CHECKED against N3220.

## Sources

- https://en.cppreference.com/w/c/language/arithmetic_types (checked: type minimums, data models, two's complement in C23, `bool` keyword, `_BitInt`, decimal types and `__STDC_IEC_60559_DFP__`, `FLT_EVAL_METHOD`).
- https://en.cppreference.com/w/c/types/integer (checked: `intN_t`, least, fast, `intptr_t`, width macros, `PRI` macros, `intmax_t` not bit-precise in C23).
- https://en.cppreference.com/w/c/numeric/bit_manip (checked: list of `stdc_` macros and endian macros. The page does not state return types, which were not verified).
- https://gcc.gnu.org/projects/c-status.html (checked: `<stdckdint.h>` GCC 14, `_BitInt` GCC 14 on listed targets, `typeof`, `constexpr`, and `auto` GCC 13).
- https://clang.llvm.org/c_status.html (checked: `_BitInt` clang 15, `typeof` 16, `auto` 18, `<stdckdint.h>` 18, `constexpr` 19).
- https://www.open-std.org/jtc1/sc22/wg14/ (checked: C23 is ISO/IEC 9899:2024. N3220 is the draft).
- ISO/IEC 9899:2018 clauses 5.2.4.2.1, 6.3.1.1, 6.3.1.4, and 6.3.1.8: cited from memory, not fetched.
- https://gcc.gnu.org/onlinedocs/gcc/Optimize-Options.html (named for `-ffast-math`. NOT fetched.)
- Content without a source is the author's own design. This includes the task design and the test values.
