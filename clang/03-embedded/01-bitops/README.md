# Fixed-Width Types and Bit Manipulation in C23

> **Level:** Beginner · **Time:** 3-4 hours · **Tested with:** ISO C23 (`-std=c23`), GCC 14.2 and glibc 2.41

## What you will build

You build a small C library that computes CRC-32 checksums in two ways. The first way uses a lookup table. The second way works bit by bit. The library also swaps the bytes of a 32-bit number. It uses the C23 header `<stdbit.h>` to count bits. A test program checks each function against known values.

## What you will learn

- Use fixed-width integer types from `<stdint.h>`.
- Print fixed-width values with the format macros from `<inttypes.h>`.
- Apply the bitwise operators to build masks, shifts, and byte swaps.
- Implement CRC-32 with a lookup table and with a bit-by-bit loop.
- Explain little-endian and big-endian byte order.
- Use the C23 functions in `<stdbit.h>` to count and test bits.

## Before you start

### Prerequisites

- You can compile and run a C program with `gcc` and `make`.
- You can write a function in C that takes a pointer and a length.
- You know what a binary number and a hexadecimal number are.

### Setup

1. Install `gcc` 14 or newer (or `clang` 19 or newer) and `make`. The C library must provide `<stdbit.h>` (glibc 2.39 or newer).
2. Open the project folder and run these commands. The `make test` command builds and runs the tests. The tests fail until you finish the tasks.
```
cd project
make test      # builds and runs the tests; they fail until you finish the tasks
make           # builds the demo program ./crc32_demo
make clean
```

The finished code is in `solution/`. Use the same commands there.

Each theory section ends with a Source line. "Checked" means the fact was read in that source or run with GCC 14.2. All code is C23 and compiles with `-std=c23 -Wall -Wextra -Wpedantic`.

## 1. The size of the basic types is not fixed

1. The C standard gives only minimum ranges. `char` has `CHAR_BIT` bits (at least 8). `short` and `int` have at least 16 bits. `long` has at least 32 bits. `long long` has at least 64 bits.
2. `sizeof(char)` is always 1. Every other size is a multiple of `sizeof(char)`. A "byte" in C is a `char`, not always 8 bits (some DSP chips use 16 or 32).
3. The common data models: ILP32 (32-bit Linux, 32-bit ARM: `int`, `long`, pointer are 32 bits), LP64 (64-bit Linux and macOS: `long` and pointer are 64 bits), LLP64 (64-bit Windows: `long` is 32 bits, pointer is 64 bits). The same source can behave in a different way on each.
4. Use `sizeof` and `CHAR_BIT` from `<limits.h>` to ask the compiler. Never hard-code 8 or 32 in portable code.
```c
#include <limits.h>
#include <stdio.h>

int main(void)
{
    printf("char bits: %d\n", CHAR_BIT);
    printf("int: %zu bytes, long: %zu bytes, pointer: %zu bytes\n",
           sizeof(int), sizeof(long), sizeof(void *));
    printf("INT_MAX = %d, INT_WIDTH = %d\n", INT_MAX, INT_WIDTH);
}
```
5. C23 adds the `*_WIDTH` macros to `<limits.h>` (for example `INT_WIDTH`, `LLONG_WIDTH`, `UCHAR_WIDTH`). They give the number of value bits plus the sign bit. Before C23 you had to compute the width from `CHAR_BIT * sizeof(T)`. That can be wrong when a type has padding bits.
6. C23 requires two's complement for all signed integer types. Older standards also allowed ones' complement and sign-magnitude. The range of a signed type with N bits is -2^(N-1) to 2^(N-1)-1. Signed overflow is still undefined behavior.

Source: https://en.cppreference.com/w/c/types/integer (checked: type families, `_WIDTH` macros in C23). https://en.cppreference.com/w/c/language/arithmetic_types (data models and minimum sizes: NOT fetched; common knowledge, `sizeof` output checked on LP64 only). Two's complement in C23: ISO/IEC 9899:2024 (draft N3220) https://www.open-std.org/jtc1/sc22/wg14/www/docs/n3220.pdf (NOT checked online).

## 2. Fixed-width types in `<stdint.h>`

1. Exact-width types `intN_t` and `uintN_t` have exactly N bits and no padding bits. They are optional. A platform with 9-bit bytes has no `int8_t`. Use them for data formats, registers, and protocols.
2. `int_leastN_t` and `uint_leastN_t` are the smallest type with at least N bits. They are required for N = 8, 16, 32, 64.
3. `int_fastN_t` and `uint_fastN_t` are the fastest type with at least N bits. On x86-64 glibc, `int_fast16_t` is 64 bits wide, so do not store them in a file or send them on a network.
4. `intptr_t` and `uintptr_t` can hold a `void *` and convert back. `intmax_t` and `uintmax_t` are the widest types. Since C23 they exclude bit-precise types.
5. Limit macros: `INT32_MIN`, `INT32_MAX`, `UINT32_MAX`, `SIZE_MAX`, and so on. C23 adds `INT32_WIDTH` and friends.
6. Constant macros: `UINT64_C(0xFFFF)` makes a constant with the correct suffix for `uint_least64_t`.
```c
#include <stdint.h>

uint8_t  flags      = 0;
int16_t  temp_x10   = -123;       // 12.3 degrees below zero
uint32_t serial     = 0xDEADBEEF;
uint64_t big        = UINT64_C(0x1234'5678'9ABC'DEF0);
static_assert(sizeof(uint32_t) == 4);
static_assert(UINT32_WIDTH == 32);
```
7. Use `size_t` for object sizes and array indexes, and `ptrdiff_t` for pointer differences. Do not use `uint32_t` for them.
8. Use plain `char` only for text. Its signedness is implementation-defined (signed on x86, unsigned on most ARM Linux). Use `unsigned char` or `uint8_t` for raw bytes. In C23, `unsigned char` is the type that you use to look at the bytes of an object.
9. Use `bool`, `true`, `false` (keywords in C23). `<stdbool.h>` is still allowed and is now empty of macros that matter. `sizeof(bool)` is not 1 bit: it is at least 1 byte.

Source: https://en.cppreference.com/w/c/types/integer (checked). https://en.cppreference.com/w/c/types/boolean (bool keywords in C23: NOT fetched; compile-checked with GCC 14.2).

## 3. Integer constants and their types

1. A constant has the first type in a list where its value fits. A decimal constant without a suffix is `int`, then `long`, then `long long`. A hex, octal, or binary constant can also become an unsigned type.
2. Suffixes: `u` (unsigned), `l` (long), `ll` (long long), `wb` (bit-precise type, C23). You can combine them: `ull`, `uwb`. Write `ll` in matching case (`LL`, not `lL`).
3. C23 adds binary constants (`0b1011`) and the digit separator `'`. The compiler ignores the separator. You may not put it at the start or at the end of a number.
4. `-1` is the unary minus applied to the constant `1`. For this reason `-2147483648` has type `long` on a platform where `int` has 32 bits, because `2147483648` does not fit in `int`.
5. A hex constant that ends in `e` or `E` must be separated from a following `+` or `-`. `0xE+2` is a syntax error. `0xE + 2` is correct.
6. Use `1u << 31`, not `1 << 31`. The plain `1` is a signed `int`, and the shift moves a bit into the sign bit.
```c
constexpr uint32_t MASK   = 0b1111'0000'1111'0000u;
constexpr uint64_t BIG    = 18'446'744'073'709'551'615ull;
constexpr unsigned HIGH   = 1u << 31;
constexpr long long MIN64 = -9'223'372'036'854'775'807ll - 1;
```
7. Why `-9223372036854775807ll - 1`: the constant `9223372036854775808` does not fit in `long long`, so you cannot write `INT64_MIN` as one literal. Use the macro `INT64_MIN`.

Source: https://en.cppreference.com/w/c/language/integer_constant (checked: forms, suffixes, digit separators, type selection, `0xE+2` rule).

## 4. `constexpr`, `static_assert`, `typeof`, `enum` with a fixed type (C23)

1. `constexpr` objects (C23) are compile-time constants that you can use in array sizes, `case` labels, and bit-field widths. Unlike `#define`, they have a type and a scope. They are objects, so they can have an address.
2. `static_assert(expr);` needs no message in C23. `static_assert(expr, "msg");` is still valid. Use it to check sizes, widths, and layouts at build time.
3. `typeof(x)` and `typeof_unqual(x)` are standard in C23.
4. An enum can name its underlying type. `enum reg_state : uint8_t { OFF, ON };` has the size of `uint8_t`. This stops the compiler from choosing `int` for a data-format enum.
```c
enum mode : uint8_t { MODE_IDLE = 0, MODE_RUN = 1, MODE_FAULT = 255 };
static_assert(sizeof(enum mode) == 1);
constexpr size_t TABLE_SIZE = 256;
static uint32_t table[TABLE_SIZE];
```
5. `nullptr` (type `nullptr_t`) replaces `NULL` as a null pointer constant. Use it for pointers.
6. `[[nodiscard]]`, `[[maybe_unused]]`, `[[deprecated]]` are standard attributes in C23. `[[maybe_unused]]` stops the warning for an unused constant or parameter, as the starter code does.

Source: https://en.cppreference.com/w/c/language/constexpr (NOT fetched; compile-checked with GCC 14.2). https://en.cppreference.com/w/c/language/enum (enum underlying type: NOT fetched; compile-checked: `sizeof(enum small) == 1`). https://gcc.gnu.org/gcc-14/changes.html (checked: `-std=c23`, `<stdckdint.h>`, `_BitInt`; it does not list the other items).

## 5. Format macros in `<inttypes.h>`

1. `printf("%u", x)` is wrong when `x` is `uint32_t` on a platform where that type is `unsigned long`. Use `PRIu32`, `PRId32`, `PRIx32`, `PRIX32`, `PRIo32`, and the same for 8, 16, 64, `LEAST`, `FAST`, `MAX`, `PTR`.
2. The macro expands to a string literal such as `"u"` or `"lu"`. Place it between two string literals so that the compiler joins them.
3. For `scanf` use `SCNu32`, `SCNx64`, and so on.
4. For `size_t` use `%zu`, for `ptrdiff_t` use `%td`, for `intmax_t` use `%jd`. These length modifiers need no macro.
5. A `uint8_t` or `uint16_t` argument is promoted to `int` in `printf`. `PRIu8` is still the correct specifier.
```c
uint32_t v = 0xCAFEu;
printf("dec %" PRIu32 "  hex 0x%08" PRIX32 "\n", v, v);
uint64_t w = UINT64_MAX;
printf("%" PRIu64 "\n", w);
size_t n = sizeof v;
printf("%zu\n", n);
uint32_t parsed;
sscanf("ff", "%" SCNx32, &parsed);
```

Source: https://en.cppreference.com/w/c/types/integer (checked: `PRI*` and `SCN*` families and the string-literal join).

## 6. Bitwise operators: exact rules

1. `&`, `|`, `^` apply the usual arithmetic conversions to both operands. `~` applies the integer promotions to its one operand.
2. Integer promotion: a type narrower than `int` (`uint8_t`, `uint16_t`, `char`, `bool`) becomes `int` first. So `~(uint8_t)0x0F` is the `int` value `-16` (all high bits set), not `0xF0`. Cast the result back: `(uint8_t)~x`.
3. The shift operators promote each operand separately. The result has the promoted type of the left operand.
4. A shift count that is negative or is greater than or equal to the width of the promoted left operand is undefined behavior. `1u << 32` is undefined on a 32-bit `unsigned`.
5. Left shift of an unsigned value wraps (modulo 2^N). Left shift of a signed value is defined only when the result fits.
6. Right shift of an unsigned value or a non-negative signed value divides by 2^n. Right shift of a negative signed value is implementation-defined (GCC and Clang do an arithmetic shift).
7. Precedence: `==` and `!=` bind tighter than `&`, `^`, `|`. So `x & 1 == 0` means `x & (1 == 0)`. Always write `(x & 1) == 0`. GCC warns with `-Wparentheses`.
8. Order from tight to loose: `~` > `<<` `>>` > `<` `>` > `==` `!=` > `&` > `^` > `|` > `&&` > `||`.
9. `&&` and `||` are logical and short-circuit. `&` and `|` are bitwise and always evaluate both sides. Do not mix them.
```c
uint8_t x = 0x0F;
int wrong = ~x;                 // -16
uint8_t right = (uint8_t)~x;    // 0xF0
bool odd  = (x & 1u) != 0;
uint32_t hi = 1u << 31;         // 0x80000000
int32_t neg = -1000;
int32_t half = neg >> 1;        // -500 on GCC and Clang (implementation-defined)
```

Source: https://en.cppreference.com/w/c/language/operator_arithmetic (checked: promotions, shift rules, `~` rule). The precedence order was checked against https://en.cppreference.com/w/c/language/operator_precedence (NOT fetched) and by compiling with `-Wparentheses` (GCC warned).

## 7. The five core bit operations

Treat every operation as a function of a value, a bit index, and a mask.
```c
#define BIT(n)            (1u << (n))

static inline uint32_t bit_set(uint32_t v, unsigned n)    { return v |  BIT(n); }
static inline uint32_t bit_clear(uint32_t v, unsigned n)  { return v & ~BIT(n); }
static inline uint32_t bit_toggle(uint32_t v, unsigned n) { return v ^  BIT(n); }
static inline bool     bit_test(uint32_t v, unsigned n)   { return (v >> n) & 1u; }

static inline uint32_t field_get(uint32_t v, unsigned lo, uint32_t mask)
{
    return (v >> lo) & mask;
}

static inline uint32_t field_set(uint32_t v, unsigned lo, uint32_t mask, uint32_t x)
{
    return (v & ~(mask << lo)) | ((x & mask) << lo);
}
```
1. Set with OR. Clear with AND and the complement. Toggle with XOR. Test with AND, then compare with 0.
2. Always mask the new value in `field_set`, so a too-large value cannot damage its neighbours.
3. `n` must be less than the width of the type. Add `assert(n < 32)` in debug builds.
4. A mask of `n` low bits: `(1u << n) - 1u` works for `n < 32`. For `n == 32` use `n == 32 ? UINT32_MAX : ...`.
5. Clear the lowest set bit: `x & (x - 1)`. Isolate the lowest set bit: `x & -x` (for unsigned `x`, use `x & (~x + 1u)`). Test for a power of two: `x != 0 && (x & (x - 1)) == 0`. In C23 prefer `stdc_has_single_bit(x)`.
6. Swap two values without a temporary with XOR: it works but it is no faster than a temporary on a modern compiler and it fails when both names are the same object.
7. Round `x` up to a multiple of a power of two `a`: `(x + a - 1) & ~(a - 1)`. Check for overflow in `x + a - 1` first.
8. Rotate left by `n` (0 < n < 32): `(x << n) | (x >> (32 - n))`. GCC and Clang compile this pattern to one `rol` instruction. C23 has no rotate function.

Source: facts in this section were checked by compiling and running them with GCC 14.2 (see the Verification status section). They come from the operator rules of https://en.cppreference.com/w/c/language/operator_arithmetic (checked).

## 8. `<stdbit.h>` (C23) in full

The header defines type-generic macros. Each accepts an unsigned type (`unsigned char`, `unsigned short`, `unsigned int`, `unsigned long`, `unsigned long long`, and in C23 also unsigned bit-precise and extended unsigned types where supported). Each has suffixed functions, for example `stdc_count_ones_ui(unsigned int)`.

| Macro | Result | Value for input 0 |
|---|---|---|
| `stdc_leading_zeros(x)` | count of 0 bits from the top | width of the type |
| `stdc_leading_ones(x)` | count of 1 bits from the top | 0 |
| `stdc_trailing_zeros(x)` | count of 0 bits from the bottom | width of the type |
| `stdc_trailing_ones(x)` | count of 1 bits from the bottom | 0 |
| `stdc_first_leading_zero(x)` | 1-based index from the top of the first 0 bit | 1 |
| `stdc_first_leading_one(x)` | 1-based index from the top of the first 1 bit | 0 |
| `stdc_first_trailing_zero(x)` | 1-based index from the bottom of the first 0 bit | 1 |
| `stdc_first_trailing_one(x)` | 1-based index from the bottom of the first 1 bit | 0 |
| `stdc_count_zeros(x)` | number of 0 bits | width of the type |
| `stdc_count_ones(x)` | number of 1 bits (popcount) | 0 |
| `stdc_has_single_bit(x)` | true if `x` is a power of two | false |
| `stdc_bit_width(x)` | number of bits needed (floor(log2 x) + 1) | 0 |
| `stdc_bit_floor(x)` | largest power of two not above `x` | 0 |
| `stdc_bit_ceil(x)` | smallest power of two not below `x` | 1 |

1. The return type of the counting macros is `unsigned int`. `stdc_has_single_bit` returns `bool`. `stdc_bit_floor` and `stdc_bit_ceil` return the type of the argument.
2. The argument must be an unsigned integer type. A signed argument is a constraint violation. Cast with care: `stdc_count_ones((unsigned)x)` for a negative `x` counts the bits of the two's complement value.
3. The width of the type matters: `stdc_leading_zeros((unsigned char)1)` is 7, but `stdc_leading_zeros(1u)` is 31. A plain `uint8_t` argument is an `unsigned char`, not an `int`, because the macro looks at the type of the expression before any promotion. Do not write `stdc_leading_zeros(a + b)` with 8-bit `a` and `b`: the sum is an `int` and GCC 14.2 rejects it with the error "has signed type" (checked).
4. `stdc_bit_ceil(x)` is undefined when the result does not fit in the type. Check `x <= (UINT_MAX >> 1) + 1` first.
5. The header also defines `__STDC_ENDIAN_LITTLE__`, `__STDC_ENDIAN_BIG__`, and `__STDC_ENDIAN_NATIVE__`. GCC 14.2 on x86-64 gives 1234 for little, 4321 for big, and `NATIVE` equal to `LITTLE`.
6. The header is a library feature. glibc added it in 2.39. musl and older glibc do not have it. Check with `__has_include(<stdbit.h>)` and fall back to `__builtin_popcount` and friends.
7. Typical uses: find the lowest set bit in a bitmap (`stdc_trailing_zeros`), find the highest set bit (`stdc_bit_width(x) - 1`), round a size up to a power of two (`stdc_bit_ceil`), count flags (`stdc_count_ones`).
```c
#include <stdbit.h>

unsigned lowest_bit_index(uint32_t map)           // map must be non-zero
{
    return stdc_trailing_zeros(map);
}

size_t round_up_pow2(unsigned n)                  // n <= 2^31
{
    return stdc_bit_ceil(n);
}

#if __STDC_ENDIAN_NATIVE__ == __STDC_ENDIAN_LITTLE__
constexpr bool host_is_little = true;
#else
constexpr bool host_is_little = false;
#endif

```
To test for the header in a portable build, write `#if __has_include(<stdbit.h>)`.

Verified values (GCC 14.2, glibc 2.41): `stdc_leading_zeros(0u)` is 32. `stdc_first_trailing_one(8u)` is 4. `stdc_bit_floor(100u)` is 64. `stdc_bit_ceil(100u)` is 128. `stdc_bit_ceil(0u)` is 1. `stdc_leading_ones(0xF0000000u)` is 4. `stdc_count_ones((unsigned char)0xFF)` is 8.

Source: https://en.cppreference.com/w/c/numeric/bit_manip (checked: names and one-line meanings, C23 status; the zero-input table and the suffixes were NOT on that page and were checked by running the code, except `stdc_first_leading_zero(0)` and `stdc_count_zeros(0)`, which come from the C23 text and were not run). https://www.open-std.org/jtc1/sc22/wg14/www/docs/n3220.pdf section 7.18 (NOT fetched).

## 9. Checked arithmetic: `<stdckdint.h>` (C23)

1. `ckd_add(&result, a, b)`, `ckd_sub`, `ckd_mul` compute the exact mathematical result and store it, wrapped, in `result`. They return `true` if the value did not fit and `false` if it fit.
2. The three operands may have different types. `result` points to any integer type except plain `char`, `bool`, and bit-precise types. The check uses the type of `*result`.
3. Use the functions for sizes and offsets that come from input. They replace hand-written tests such as `a > SIZE_MAX - b`.
```c
#include <stdckdint.h>

bool total_size(size_t count, size_t elem, size_t header, size_t *out)
{
    size_t body;
    if (ckd_mul(&body, count, elem))
        return false;
    return !ckd_add(out, body, header);
}
```
Verified: `ckd_add(&r, INT_MAX, 1)` returns true with `r == INT_MIN`. `ckd_mul(&c, 20, 20)` with `unsigned char c` returns true with `c == 144`.

Source: https://gcc.gnu.org/gcc-14/changes.html (checked: GCC 14 adds `<stdckdint.h>`). The cppreference page https://en.cppreference.com/w/c/numeric/checked_arithmetic returned HTTP 404 on 2026-12-14, so the semantics come from running the code.

## 10. Endianness and byte order

1. A little-endian CPU stores the least significant byte at the lowest address (x86, x86-64, and ARM in its usual setup). A big-endian CPU stores the most significant byte first. Network protocols (IP, TCP) use big-endian, called network byte order.
2. Byte order matters only when you look at an object as bytes: when you write a file, send a packet, or read a hardware register through a byte pointer. Arithmetic on values does not depend on it.
3. Do not detect the byte order with a pointer cast. Use `__STDC_ENDIAN_NATIVE__` at compile time.
4. Read and write wire formats byte by byte with shifts. This code is correct on any CPU, has no alignment problem, and has no aliasing problem.
```c
static inline uint32_t load_be32(const uint8_t *p)
{
    return (uint32_t)p[0] << 24 | (uint32_t)p[1] << 16 |
           (uint32_t)p[2] << 8  | (uint32_t)p[3];
}

static inline void store_be32(uint8_t *p, uint32_t v)
{
    p[0] = (uint8_t)(v >> 24);
    p[1] = (uint8_t)(v >> 16);
    p[2] = (uint8_t)(v >> 8);
    p[3] = (uint8_t)v;
}
```
5. Cast each byte to `uint32_t` before you shift. Without the cast, `p[0] << 24` promotes to `int`, and a value of 128 or more moves into the sign bit (undefined behavior).
6. Do not write `*(uint32_t *)p`. It breaks the alignment rule on some CPUs and the strict aliasing rule on all of them. If you need a native-order load, use `memcpy`.
```c
uint32_t load_native32(const void *p)
{
    uint32_t v;
    memcpy(&v, p, sizeof v);
    return v;
}
```
Modern compilers turn this `memcpy` into a single load instruction.
7. POSIX gives `htonl`, `htons`, `ntohl`, `ntohs` in `<arpa/inet.h>` for 32-bit and 16-bit values. Linux and BSD give `htobe32`, `be32toh`, `htole32`, `le32toh` (and 16 and 64 bit versions) in `<endian.h>`. GCC and Clang give `__builtin_bswap16`, `__builtin_bswap32`, `__builtin_bswap64`. C23 has no standard byte swap function.
8. A manual `swap32` with shifts and masks is also correct. GCC and Clang recognise it and emit one `bswap` instruction at `-O2`.
9. Never send a `struct` over the network by writing its memory. The padding bytes, the byte order, and the size of each member differ between platforms.

Source: https://man7.org/linux/man-pages/man3/byteorder.3.html (checked: `htonl`, `htons`, `ntohl`, `ntohs`, header `<arpa/inet.h>`, POSIX.1-2008, network order is most significant byte first; the page does not describe the `<endian.h>` functions, see `endian(3)`: NOT fetched). https://en.cppreference.com/w/c/numeric/bit_manip (checked: the `__STDC_ENDIAN_*` macros exist).

## 11. Bit-fields

1. A bit-field declares a member with a width in bits: `unsigned mode : 3;`.
2. Allowed types: `unsigned int`, `signed int`, `bool` (width 1), and in C23 bit-precise types. Plain `int` has implementation-defined signedness for a bit-field. Always write `unsigned` or `signed`.
3. The layout is implementation-defined: bit order inside the unit (low-to-high on GCC for little-endian, but other compilers differ), whether a field may cross a unit boundary, and the padding. You cannot take the address of a bit-field, and `offsetof` on one is undefined.
4. For this reason do not use bit-fields to match a hardware register layout or a wire format that must be portable. Use masks and shifts. Use bit-fields for packing private flags in memory.
5. A zero-width unnamed bit-field (`unsigned : 0;`) forces the next field to start at the next unit.
6. Bit-field operations are not atomic and a write to one field can write the whole unit. Do not share them between threads without a lock.
```c
struct packet_flags {
    unsigned version : 3;
    unsigned urgent  : 1;
    unsigned kind    : 4;
};
static_assert(sizeof(struct packet_flags) == 4);   // typical, not guaranteed
```

Source: https://en.cppreference.com/w/c/language/bit_field (checked: allowed types, implementation-defined parts, `&` and `offsetof` rules, C23 bit-precise types).

## 12. Bit-precise integers `_BitInt(N)` (C23)

1. `_BitInt(N)` is a signed integer with exactly N bits (N from 2). `unsigned _BitInt(N)` has N bits (N from 1). The suffix `wb` and `uwb` makes constants of these types.
2. They do not promote to `int` like `uint8_t`. Arithmetic wraps at N bits for the unsigned form.
3. Support is optional. GCC 14 supports them on x86-64, IA-32, and AArch64. Use `BITINT_MAXWIDTH` from `<limits.h>` to learn the largest N.
4. `printf` has the length modifier `wN` for them only in newer libraries. Cast to `unsigned` or `unsigned long long` to print.
```c
unsigned _BitInt(24) x = 0xFFFFFFuwb;
x++;                          // wraps to 0
printf("%u\n", (unsigned)x);  // 0
```

Source: https://en.cppreference.com/w/c/language/integer_constant (checked: `wb` and `uwb` suffixes and their types). https://gcc.gnu.org/gcc-14/changes.html (checked: `_BitInt` on IA-32, x86-64, AArch64 little-endian). The wrap result was run with GCC 14.2.

## 13. CRC-32 in detail

1. CRC means cyclic redundancy check. It finds accidental changes in data (a flipped bit, a burst of errors). It is not a security tool: an attacker can build data with any CRC value. Use a hash such as SHA-256 plus a key (HMAC) against an attacker.
2. CRC-32 treats the data as a polynomial over GF(2) (arithmetic where add is XOR) and divides it by a fixed polynomial. The remainder is the CRC.
3. The IEEE 802.3 polynomial is `0x04C11DB7`. The reflected (bit-reversed) form is `0xEDB88320`. The "reflected" algorithm processes the lowest bit of each byte first and shifts right. Ethernet, zlib, PNG, and gzip use it.
4. Parameters (the "CRC-32/ISO-HDLC" set): width 32, poly `0x04C11DB7`, init `0xFFFFFFFF`, reflect in and out, final XOR `0xFFFFFFFF`, check value `0xCBF43926` for the ASCII text `123456789`.
5. Bit-by-bit algorithm (8 steps per byte):
```c
uint32_t crc32_naive(const uint8_t *data, size_t len)
{
    uint32_t crc = 0xFFFFFFFFu;
    for (size_t i = 0; i < len; i++) {
        crc ^= data[i];
        for (int bit = 0; bit < 8; bit++)
            crc = (crc & 1) ? (crc >> 1) ^ 0xEDB88320u : crc >> 1;
    }
    return crc ^ 0xFFFFFFFFu;
}
```
6. Table algorithm: the 8 steps for each byte value 0 to 255 do not depend on the data. Compute them once.
```c
static uint32_t table[256];

void crc32_init(void)
{
    for (uint32_t i = 0; i < 256; i++) {
        uint32_t crc = i;
        for (int bit = 0; bit < 8; bit++)
            crc = (crc & 1) ? (crc >> 1) ^ 0xEDB88320u : crc >> 1;
        table[i] = crc;
    }
}

uint32_t crc32_update(const uint8_t *data, size_t len)
{
    uint32_t crc = 0xFFFFFFFFu;
    for (size_t i = 0; i < len; i++)
        crc = (crc >> 8) ^ table[(crc ^ data[i]) & 0xFF];
    return crc ^ 0xFFFFFFFFu;
}
```
7. The table is shared state. Fill it before any thread uses it, or compute it at compile time with a `constexpr` function in a language that has one. C23 `constexpr` is for objects only, so you cannot build the table in a `constexpr` initializer with a loop. A common choice is a static initializer list that a generator script prints.
8. To process data in chunks, keep the running value without the final XOR, and apply the final XOR at the end. A function with the signature `uint32_t crc32_continue(uint32_t crc, const uint8_t *p, size_t n)` that starts with `crc = ~crc` and ends with `return ~crc` supports `crc32_continue(crc32_continue(0, a, na), b, nb)`.
9. Faster methods: slicing-by-4 and slicing-by-8 use 4 or 8 tables, and CPUs with the SSE4.2 `crc32` instruction or the ARMv8 CRC instructions compute CRC-32C (a different polynomial) in hardware.
10. Test known values: `""` gives `0x00000000`, `"a"` gives `0xE8B7BE43`, `"123456789"` gives `0xCBF43926`. Always test the empty input and a one-byte input.

Source: the check value and the parameters were verified by running the code (module tests). External catalogue (NOT fetched): https://reveng.sourceforge.io/crc-catalogue/all.htm for the name "CRC-32/ISO-HDLC".

## 14. Pitfalls checklist

1. `~` on a narrow type gives a negative `int`. Cast the result.
2. `x & MASK == VALUE` is wrong. Write `(x & MASK) == VALUE`.
3. `1 << 31` is a signed overflow. Write `1u << 31`.
4. Shift by the width or more is undefined. Guard variable shift counts.
5. `char` can be signed. A byte `0x80` read as `char` becomes -128 and then sign-extends when you widen it. Use `unsigned char` or `uint8_t`.
6. `int_fast32_t` has a different size on each platform. Do not put it in a data format.
7. `%d` with `uint32_t` is wrong when the value is above `INT_MAX`. Use `PRIu32`.
8. A pointer cast to read the bytes of a different type breaks strict aliasing. Use `memcpy` or `unsigned char *`.
9. Bit-field layout is not portable.
10. `sizeof(struct)` can include padding. Do not compute a wire size with `sizeof`.
11. `bool` arithmetic: `bool b = 256;` is `true` (any non-zero), but `uint8_t b = 256;` is 0.
12. Signed right shift of a negative value is implementation-defined. Use unsigned types for bit work.

## Coming from another language

- Java: `int` is always 32 bits and `long` is always 64 bits. In C you pick `int32_t` or `int64_t` to get that guarantee. `Integer.bitCount` is `stdc_count_ones`.
- Python: integers have no size limit. In C you must mask results, for example `& 0xFFFFFFFF`.
- JavaScript: bit operators work on 32-bit signed values. In C you choose the type.

## Project tasks

1. **Table.** Goal: declare the 256-entry static table and fill it in `crc32_init()`. Hint: for each `i`, run 8 shift steps with the polynomial. Tests: the table-based CRC of `123456789` must be `0xCBF43926`, so a wrong table fails.
2. **Table CRC.** Goal: implement `crc32_update()`. Hint: start with `0xFFFFFFFF`, finish with an XOR of `0xFFFFFFFF`. Tests: check `123456789`, the empty input (0), and the text `a` (`0xE8B7BE43`).
3. **Naive CRC.** Goal: implement `crc32_naive()` with no table. Tests: same values as task 2, and both functions must agree.
4. **Byte swap.** Goal: implement `swap32()`. Tests: `0x12345678` becomes `0x78563412`, and a double swap gives the input.
5. **Bit helpers.** Goal: implement `bit_count32`, `is_power_of_two32`, and `bit_width32` with `<stdbit.h>`. Tests: 0, 1, powers of two, `0xFFFFFFFF`, and 255 and 256.

## Run the tests

```
cd solution && make test
```

Expected result for `solution/`: `20 passed, 0 failed`. In `project/` the tests fail until you finish all tasks (`5 passed, 15 failed` for the unchanged starter).

## Common mistakes

- Use `%u` for `uint32_t`. Use `PRIu32` instead.
- Forget the start value `0xFFFFFFFF` or the final XOR. The CRC is then wrong.
- Shift a signed value to the right. Use unsigned types.
- Write `1 << 31` with a signed `1`. Write `1u << 31`.
- Read `uint8_t index = crc ^ byte` without a mask. Mask the value to 8 bits.

## Going further

- Add `crc32_update` with a running CRC value so that you can process data in chunks.
- Write `swap64` and a function that detects the endianness of the host at run time.
- Use `stdc_leading_zeros` and `stdc_trailing_zeros` to write a function that finds the lowest set bit.
- Write a slicing-by-4 CRC that uses four tables.

## Verification status

Run on 2026-12-14 with GCC 14.2.0 on Debian (glibc 2.41):

- `solution/`: `make test` gave `20 passed, 0 failed`. `make asan` (address and undefined-behaviour sanitizers) gave `20 passed, 0 failed`. `make` and `./crc32_demo` printed `PASS`.
- `project/`: `make` builds with no warnings. `make test` gave `5 passed, 15 failed` and exit code 2, as designed.
- The code snippets in the theory outline (bit helpers, `load_be32`, `ckd_mul`, `constexpr`, enum with a fixed type, bit-field `static_assert`, `SCNx32`) were compiled together with GCC 14.2 and `-std=c23 -Wall -Wextra -Wpedantic` with no warning, and the printed values matched the notes.
- clang 19: NOT RUN for this module.

## Sources

- https://en.cppreference.com/w/c/types/integer : type families, `_WIDTH` macros, `PRI*` and `SCN*` families, the string-literal join (checked). Also used for the `UINT64_C` and integer limit facts in sections 1 to 5.
- https://en.cppreference.com/w/c/language/arithmetic_types : data models and minimum sizes (NOT fetched; `sizeof` output checked on LP64 only).
- https://www.open-std.org/jtc1/sc22/wg14/www/docs/n3220.pdf : ISO/IEC 9899:2024 draft, two's complement in C23 and section 7.18 on bit utilities (NOT checked online).
- https://en.cppreference.com/w/c/types/boolean : `bool` keywords in C23 (NOT fetched; compile-checked with GCC 14.2).
- https://en.cppreference.com/w/c/language/integer_constant : constant forms, suffixes, digit separators, type selection, the `0xE+2` rule, `wb` and `uwb` suffixes (checked).
- https://en.cppreference.com/w/c/language/constexpr : `constexpr` objects (NOT fetched; compile-checked with GCC 14.2).
- https://en.cppreference.com/w/c/language/enum : enum underlying type (NOT fetched; compile-checked).
- https://gcc.gnu.org/gcc-14/changes.html : GCC 14 C23 support, `-std=c23`, `<stdckdint.h>`, `_BitInt` on IA-32, x86-64, and AArch64 (checked; the page does not list `constexpr`, `bool`, digit separators, or `<stdbit.h>`, which were checked only by compiling with GCC 14.2).
- https://en.cppreference.com/w/c/language/operator_arithmetic : integer promotions, shift rules, `~` rule (checked). Used for the bitwise rules in section 6 and the bit operations in section 7.
- https://en.cppreference.com/w/c/language/operator_precedence : operator precedence (NOT fetched; the order was also checked by compiling with `-Wparentheses`).
- https://en.cppreference.com/w/c/numeric/bit_manip : names, one-line meanings, and C23 status of the `stdc_*` macros, the `__STDC_ENDIAN_*` macros (checked). The zero-input table and the suffixes were checked by running the code, except `stdc_first_leading_zero(0)` and `stdc_count_zeros(0)` (from the C23 text, not run).
- https://en.cppreference.com/w/c/language/bit_field : allowed types, implementation-defined parts, `&` and `offsetof` rules, C23 bit-precise types (checked).
- https://en.cppreference.com/w/c/numeric/checked_arithmetic : returned HTTP 404 on 2026-12-14, not used as a source. The `ckd_*` semantics come from running the code.
- https://man7.org/linux/man-pages/man3/byteorder.3.html : `htonl`, `htons`, `ntohl`, `ntohs`, header `<arpa/inet.h>`, POSIX.1-2008, network byte order (checked). The `<endian.h>` functions are not described on that page (NOT fetched; see `endian(3)`).
- https://reveng.sourceforge.io/crc-catalogue/all.htm : the name "CRC-32/ISO-HDLC" (NOT fetched).

The CRC check value `0xCBF43926` and the polynomial `0xEDB88320` were checked by running the code, not against a web source.

Content without a source is the author's own design.
