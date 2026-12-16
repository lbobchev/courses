# Undefined Behavior in C

> **Level:** Intermediate · **Time:** 4-5 hours · **Tested with:** ISO C23; gcc 14.2 and clang 19 (`-std=c23`); UBSan from the same compilers

## What you will build

You get a small C library with eight functions. Each function has one planted bug. The bug is undefined behavior (UB). You find each bug with the UndefinedBehaviorSanitizer (UBSan). Then you fix it.

The tests run under UBSan. The tests stop at the first UB. A separate demo shows how an optimizing compiler uses UB to remove code.

## What you will learn

- Explain the difference between undefined, unspecified, and implementation-defined behavior.
- Identify the common UB sources: signed overflow, bad shifts, null and out-of-bounds access, aliasing, uninitialized reads, and unsequenced side effects.
- Predict how an optimizer can use UB to change or remove code.
- Run code under UBSan and read its reports.
- Rewrite UB code into defined code with `memcpy`, wider types, and explicit checks.
- Choose between fixing the code and using flags such as `-fwrapv`.

## Before you start

Prerequisites (skills):

- You can compile a C program with `gcc` or `clang` and run it.
- You can write a function that takes pointers and integers and returns a value.
- You know what a pointer, an array, and a `struct` are.
- You can read a `Makefile` with the targets `all`, `test`, and `clean`.

Setup:

1. Install the tools. You need `gcc` 14 or `clang` 19 or newer, and `make`. UBSan ships with both compilers.
2. Run these commands in the `solution` folder or the `project` folder.

```sh
cd solution          # or: cd project
make test            # builds with UBSan and runs the 8 tests
make asan            # runs the tests again with AddressSanitizer and UBSan
make clean
cd ../demo
make run             # builds the optimizer demo four ways and runs it
make asm             # shows the generated assembly of one function
```

3. To use another compiler, run `make test CC=clang`.

## 1. The three kinds of "not fully specified" behavior

The C standard describes the behavior of a program on an abstract machine. The standard leaves some behavior open. There are four terms. Each term has a different meaning. Do not mix them.

- **Implementation-defined behavior**: the standard allows more than one result. The compiler must choose one and document it. Examples: the size of `int`, the result of `>>` on a negative signed value, and whether plain `char` is signed.
- **Unspecified behavior**: the standard allows more than one result. The compiler does not have to document the choice. The choice can change between runs. Example: the order in which function arguments are evaluated.
- **Locale-specific behavior**: implementation-defined behavior that depends on the current locale.
- **Undefined behavior (UB)**: the standard puts no requirements on the program. The program can crash, give a wrong result, seem to work, or change behavior with the next compiler version.

The standard names these terms in its "Terms, definitions, and symbols" clause (clause 3, "Behavior"). It lists all UB cases in Annex J.2. It lists implementation-defined cases in Annex J.3. It lists unspecified cases in Annex J.1. Check the clause numbers in the C23 draft N3220.

```c
#include <stdio.h>

static int noisy(int v)
{
    printf("eval %d\n", v);
    return v;
}

int main(void)
{
    /* Unspecified: the order of the two calls is not fixed. The program is still valid. */
    int sum = noisy(1) + noisy(2);
    printf("%d\n", sum);
    return 0;
}
```

Key fact: UB is a property of the whole program execution. UB is not a property of one line. If an execution meets UB, the standard says nothing about that execution. This includes the parts before the UB. The standard calls this "time travel", and compilers use it.

## 2. Why UB exists

UB lets the compiler assume that the programmer follows the rules. With this assumption, the compiler can:

- skip checks (a signed `+` never overflows),
- keep values in registers (no other pointer type changes them),
- reorder and vectorize loops (no out-of-bounds access).

The cost is on you. The compiler does not warn about most UB. A program with UB can pass all tests today. The same program can fail after a compiler upgrade, a new `-O` level, or a new CPU target.

Rule for this course: treat UB as a bug, even when "it works".

## 3. Signed integer overflow

If the result of an arithmetic operation on a signed integer type is not in the range of the type, the behavior is undefined. (C23 6.5 "Expressions", exceptional condition; Annex J.2.) Unsigned arithmetic wraps by definition (6.2.5, modulo 2^N).

```c
#include <limits.h>

int bad(int a, int b)  { return a + b; }             /* UB if a + b > INT_MAX */
unsigned ok(unsigned a, unsigned b) { return a + b; } /* wraps, defined */
```

The optimizer can turn `x + 1 > x` into the constant `1`. The demo in `demo/optimizer.c` shows this.

Other signed overflow cases:

- `-x` when `x == INT_MIN`
- `abs(INT_MIN)`
- `INT_MIN / -1` and `INT_MIN % -1`
- the `++` operator at `INT_MAX`
- `x * y` for large values

Fix patterns:

1. Use a wider type for the intermediate value: `(int)(((int64_t)a + b) / 2)`.
2. Test before you operate: `if (a > INT_MAX - b) { ... }`.
3. Use the checked arithmetic of `<stdckdint.h>` (C23): `ckd_add(&r, a, b)` returns `true` when the result does not fit.
4. Use unsigned types when you want wrap-around.

```c
#include <stdckdint.h>
#include <stdbool.h>

bool add_checked(int a, int b, int *out)
{
    return !ckd_add(out, a, b);   /* true when the sum fits */
}
```

The compiler flag `-fwrapv` (gcc and clang) makes signed overflow wrap like two's complement. The flag changes the language that you write in. Code that needs `-fwrapv` is not portable C. Source: https://gcc.gnu.org/onlinedocs/gcc/Code-Gen-Options.html

## 4. Shifts

For `E1 << E2` and `E1 >> E2`, the behavior is undefined in two cases:

- `E2` is negative.
- `E2` is greater than or equal to the width of the promoted `E1`.

For `<<` on a signed `E1`, the result must fit in the result type. In C17, a shift of a one bit into the sign bit is UB. The C23 wording is in the "Bitwise shift operators" clause of N3220. This module does NOT check that wording. Do not rely on a signed left shift into the sign bit. Use unsigned types for bit work.

`E1 >> E2` on a negative signed `E1` is implementation-defined. Usually, it is an arithmetic shift.

```c
#include <stdint.h>

uint32_t low_bits_mask(unsigned n)
{
    if (n >= 32) {
        return UINT32_MAX;
    }
    return (UINT32_C(1) << n) - 1;
}
```

Integer promotion note: `uint8_t x; x << 24` promotes `x` to `int`. A shift into bit 31 is then a signed shift. Cast first: `(uint32_t)x << 24`.

## 5. Division

Division by zero is UB for integers. (6.5.6 in C17, "Multiplicative operators".) `INT_MIN / -1` is UB because the result does not fit. Floating-point division by zero is defined when the implementation supports IEC 60559 (Annex F). The result is infinity or NaN.

```c
int mean_of(const int *v, size_t n)
{
    if (n == 0) {
        return 0;
    }
    int64_t sum = 0;
    for (size_t i = 0; i < n; i++) {
        sum += v[i];
    }
    return (int)(sum / (int64_t)n);
}
```

## 6. Null pointers and invalid pointers

Dereferencing a null pointer is UB. A pointer is invalid in these cases:

- The pointer points to freed memory.
- The pointer points to an object whose lifetime has ended.
- The pointer points to a place past the end of an array. The one-past-the-end pointer is the exception. You can form it, but you cannot dereference it.

Using an invalid pointer value is UB in the strict reading. This is true even when you only compare the value. (6.2.4: the value becomes indeterminate when the lifetime ends.)

A check after the use is a common bug:

```c
int first(const char *s, int dflt)
{
    int c = (unsigned char)*s;   /* UB if s is NULL */
    if (s == NULL) {             /* the optimizer may delete this test */
        return dflt;
    }
    return c;
}
```

The compiler reasons: "`*s` ran, so `s` is not null, so the test is always false." The compiler removes the test. Fix: test first.

Since C23, the null pointer constant `nullptr` has its own type, `nullptr_t`. Use `nullptr` instead of `NULL` or `0` in new code: `int *p = nullptr;`. Source: https://en.cppreference.com/w/c/language/nullptr

## 7. Out-of-bounds access and pointer arithmetic

Forming a pointer more than one element past the end of an array is UB. This is true even if you do not dereference the pointer. (6.5.6, "Additive operators".) Reading or writing outside an object is also UB.

```c
static const int powers[8] = {1, 2, 4, 8, 16, 32, 64, 128};

int checked_lookup(size_t i, int *out)
{
    if (i >= sizeof powers / sizeof powers[0]) {
        return -1;
    }
    *out = powers[i];
    return 0;
}
```

A loop `for (i = 0; i <= 8; i++) powers[i]` can compile to an endless loop. It can also compile to code that never returns the right value. The compiler can assume that `i` never reaches 8.

Pointer comparison with `<` and `>` is defined only for pointers into the same array object. Pointer subtraction is defined only in the same array object. The result type is `ptrdiff_t`.

## 8. Strict aliasing and effective type

Every object has an effective type. You can access an object only in these ways:

1. Through a compatible type, or a qualified version of it.
2. Through the signed or unsigned type that matches it.
3. Through an aggregate or union type that holds one of those types.
4. Through a character type (`char`, `signed char`, `unsigned char`).

Any other access is UB. (C17 6.5 paragraphs 6 and 7. Find the same text in N3220 under the "Expressions" clause.) Source: https://en.cppreference.com/w/c/language/object

```c
#include <stdint.h>
#include <string.h>

float bits_to_float_bad(uint32_t u)
{
    return *(float *)&u;           /* UB: float lvalue reads a uint32_t object */
}

float bits_to_float(uint32_t u)
{
    float f;
    memcpy(&f, &u, sizeof f);      /* defined, and compilers turn it into one move */
    return f;
}
```

In C, unions can be used for type punning. The bytes of the inactive member are reinterpreted. (6.5.3.4 footnote on union access, in C11 and later.) This differs from C++. The `memcpy` function is the safest and most portable tool.

The optimizer uses this rule. In `set_and_read(int *i, float *f)`, the compiler can assume that `*f = 2.0f` does not change `*i`. The demo shows it. At `-O2`, the function returns `1`. With `-fno-strict-aliasing`, it returns the bit pattern of `2.0f` (1073741824).

The flag `-fno-strict-aliasing` turns this optimization off. Linux uses this flag. New code should not need it.

## 9. Alignment

A pointer that is not aligned for its type is UB to convert (6.3.2.3 paragraph 7). It is also UB to dereference. On x86, an unaligned load often works. On other CPUs, it traps. UBSan has the `alignment` check.

```c
#include <stdint.h>

uint32_t read_u32_le(const unsigned char *buf, size_t off)
{
    return (uint32_t)buf[off] | (uint32_t)buf[off + 1] << 8 |
           (uint32_t)buf[off + 2] << 16 | (uint32_t)buf[off + 3] << 24;
}
```

This code is correct for any alignment and any byte order of the host. The bytes are combined with shifts. See also `memcpy` for host-order reads.

## 10. Uninitialized objects

Reading an automatic object is UB when two conditions are true. The object was not initialized, and its address was never taken. If its address was taken, the value is indeterminate. Reading it can give an unspecified value or a trap representation. For `_Bool` and types with trap representations, this is UB. The compiler can treat the value as "both true and false". Source: https://en.cppreference.com/w/c/language/behavior (example with `_Bool`).

```c
int bad_flag(void)
{
    int x;                  /* never set */
    return x ? 1 : 2;       /* UB */
}

int good_flag(void)
{
    int x = 0;
    return x ? 1 : 2;
}
```

Good habits:

- Initialize at the point of declaration. `T x = {};` is valid in C23 (empty initializer).
- Compile with `-Wall -Wextra`. GCC warns about many uninitialized reads at `-O1` and higher (`-Wmaybe-uninitialized`).
- Use MemorySanitizer (clang only, Linux) or `valgrind` to find uninitialized reads at run time. UBSan does not find them.

Heap memory from `malloc` is uninitialized. Use `calloc` when you need zeroes. `calloc` sets all bytes to zero. On all common platforms, this gives a null pointer and `0.0` for pointers and floating-point values. The standard does not promise the null pointer result for pointers.

## 11. Unsequenced side effects

If a scalar object is modified twice between two sequence points, the behavior is undefined. This is also true when the object is modified and read between two sequence points. The exception is a read that is used only to compute the new value. C11 and C23 describe this with "sequenced before" relations (6.5 paragraph 2).

```c
int i = 0;
int a[3] = {0, 0, 0};

i = i++ + 1;       /* UB */
a[i] = i++;        /* UB */
int j = i + i++;   /* UB */
```

These operators create a sequence point:

- `&&`
- `||`
- `?:` (after the condition)
- the comma operator
- the end of a full expression
- the call of a function (after the arguments are evaluated; the order among arguments is unspecified)

Rule: modify each object at most once in each full expression. Do not read the object in another place of the same expression.

## 12. Pointer provenance

A pointer value has an origin. This origin is its provenance: the object that the pointer was derived from. Two pointers with the same address can have different provenance. The compiler can assume that a pointer from object A does not reach object B.

```c
int a[1], b[1];
int *p = &a[0] + 1;      /* one past the end of a */
int *q = &b[0];
if (p == q) {            /* may be true or false: unspecified */
    *p = 5;              /* UB: p has the provenance of a */
}
```

The C standard has not fixed provenance in all details. WG14 published a technical specification, "Pointer provenance" (ISO/IEC TS 6010), as a model for a future standard. The link https://www.open-std.org/jtc1/sc22/wg14/www/docs/n3005.pdf points to a draft. This module did NOT check the link. Check the current status on https://www.open-std.org/jtc1/sc22/wg14/ before you rely on it.

Practical rules:

- Do not create pointers from integers. The exception is a `uintptr_t` round trip of a valid pointer.
- Do not use the address of one object to reach a neighbor.
- Do not use pointers after `free` or `realloc`.

## 13. Lifetime errors

- Use after `free` (use-after-free).
- Return of the address of a local object.
- Use of a pointer into a block that `realloc` moved.
- Double `free`.

All of these cases are UB. AddressSanitizer (ASan) finds them (`make asan`). UBSan does not find them.

## 14. More UB you must know

- A function ends without `return`, and the caller uses the value. The `main` function is special. It returns 0.
- `memcpy` is called with overlapping source and destination. Use `memmove` instead.
- A null pointer is passed to a library function that needs a valid pointer. This is UB even with size 0. For example, `memcpy(dst, NULL, 0)` is UB in C17. C23 keeps the rule for most functions. Source: Annex J.2 and 7.1.4.
- A variable length array (VLA) has a size that is less than or equal to 0.
- A floating-point value is converted to an integer, and the value does not fit (6.3.1.4).
- A data race on a non-atomic object. (See 5.1.2.4 in the C23 draft.)
- Writing to a string literal or to a `const` object.
- An endless loop without side effects. Since C11, a loop whose controlling expression is not a constant expression can be assumed to end. (6.8.5 paragraph 6.)
- `va_arg` is used with the wrong type. `printf` is used with a wrong format specifier.
- `strlen` is called on an unterminated string.
- `setjmp` and `longjmp` are used with modified non-volatile local variables.

## 15. How an optimizer uses UB

The compiler works in passes. Many passes use "this path has no UB" as a fact:

| Source code | Fact that the compiler assumes | Possible result |
|---|---|---|
| `x + 1 > x` | `x + 1` does not overflow | constant `1` |
| `*p` then `if (!p)` | `p` is not null | the test is deleted |
| `a[i]` in a loop | `i` is in range | the loop bound changes |
| `*f = 2.0f; return *i;` | `f` and `i` do not alias | the old value of `*i` is reused |
| `1 << n` | `n < 32` | the compiler may use a CPU shift that masks `n` |

Run the demo.

```sh
cd demo
make run
```

Output on gcc 14.2 (x86-64) of this module:

```text
== o0
will_not_overflow(INT_MAX) = 1
set_and_read via cast alias = 1073741824
== o2
will_not_overflow(INT_MAX) = 1
set_and_read via cast alias = 1
== o2_fwrapv
will_not_overflow(INT_MAX) = 0
set_and_read via cast alias = 1
== o2_noalias
will_not_overflow(INT_MAX) = 1
set_and_read via cast alias = 1073741824
```

How to read the output:

- `will_not_overflow(INT_MAX)` is `1` even at `-O0`. The reason is that gcc folds `x + 1 > x` in the front end. Only `-fwrapv` gives the "wrapped" answer `0`.
- `set_and_read` gives the bit pattern of `2.0f` when the optimizer does not assume strict aliasing. This happens at `-O0` and with `-fno-strict-aliasing`. At `-O2`, it gives `1`.
- `make asm` shows `will_not_overflow:` as `movl $1, %eax; ret`. The comparison is gone.

Your output can differ on other compilers or versions. That is the point. The standard does not define the result.

## 16. Tools for UB

UBSan (`-fsanitize=undefined`) adds run-time checks. These are the main checks in gcc 14:

| Check | Finds |
|---|---|
| `signed-integer-overflow` | overflow in signed arithmetic |
| `shift` (`shift-base`, `shift-exponent`) | bad shift counts |
| `integer-divide-by-zero` | `x / 0` |
| `null` | null pointer use |
| `bounds` | index outside an array with a known size |
| `alignment` | misaligned pointer use |
| `vla-bound` | VLA size not positive |
| `bool`, `enum` | invalid values |
| `pointer-overflow` | pointer arithmetic that wraps |
| `object-size` | access beyond the known size of an object |
| `float-cast-overflow` | not part of `undefined`. Add it by name. |

Source: https://gcc.gnu.org/onlinedocs/gcc/Instrumentation-Options.html (list of options checked).

By default, UBSan prints a message and continues. Add `-fno-sanitize-recover=all` to stop at the first error. The process then ends with a non-zero exit code. The tests in this module use this flag.

```sh
cc -std=c23 -O1 -g -fsanitize=undefined,float-cast-overflow \
   -fno-sanitize-recover=all src/ub.c tests/test_main.c -Isrc -Itests -o t
```

Other tools:

- AddressSanitizer (`-fsanitize=address`): finds heap, stack, and global buffer errors, and use after free.
- MemorySanitizer (clang, `-fsanitize=memory`): finds uninitialized reads.
- `valgrind`: finds uninitialized reads and heap errors without a rebuild.
- Compiler warnings: `-Wall -Wextra -Wpedantic -Wshadow -Wconversion`.
- `-fanalyzer` (gcc): static path analysis for null, use after free, and more.
- Static analyzers: `clang-tidy`, `cppcheck`.

UBSan sees only the executions that your tests run. Combine UBSan with good tests and fuzzing.

## 17. Flags that change the rules

- `-fwrapv`: signed overflow wraps. Source: https://gcc.gnu.org/onlinedocs/gcc/Code-Gen-Options.html
- `-fno-strict-aliasing`: the compiler does not use type-based alias analysis.
- `-fno-delete-null-pointer-checks`: the compiler does not remove null tests after a dereference.
- `-ftrivial-auto-var-init=zero` (gcc 12 and later, clang 8 and later): fills uninitialized automatic variables with zero. This hides bugs, but it reduces the damage.

Use these flags as a safety net for old code. Do not use them as a replacement for fixing the code. Do not ship a library whose header is correct only under a special flag.

## 18. Erroneous behavior and C2y (draft, not yet standard)

C++26 added "erroneous behavior" for a read of an uninitialized variable. The value is fixed by the implementation. A diagnostic is allowed. The program is not UB. This idea is under discussion for C. This module did NOT find an adopted WG14 paper for it. Treat any claim that C2y has erroneous behavior as draft or not yet standard. Read the C2y working draft on https://www.open-std.org/jtc1/sc22/wg14/ to confirm.

WG14 has worked on other C2y items that reduce UB. Examples are a "UB in the preprocessor" clean-up and wording that clarifies undefined behavior. Read the current paper list at https://www.open-std.org/jtc1/sc22/wg14/www/projects before you cite one.

## 19. A method to remove UB

1. Compile with `-Wall -Wextra -Wpedantic -O2`. Read each warning.
2. Run all tests with UBSan and `-fno-sanitize-recover=all`.
3. Run all tests with ASan.
4. Run with MSan or `valgrind` to find uninitialized reads.
5. Fuzz the parsing code with the sanitizers on.
6. Fix the code, not the flags.

## Coming from another language

- Java, Python, JavaScript: overflow, out-of-bounds access, and null access throw an exception or have a fixed result. In C, they are UB, and nothing stops the program.
- Rust: safe Rust has no UB. C has no such wall. The sanitizers are your safety net.
- C++: most UB rules are the same. Union punning and some details differ.

## Project tasks

Work in `project/`. The file is `project/src/ub.c`. Each task has a `TODO(n)` comment. Run `make test` after each fix. A UBSan message names the file and the line.

1. **avg_of_two** (signed overflow). Goal: return the average of two `int` values without overflow. Hint: compute in `int64_t`. Test: `avg_of_two(INT_MAX, INT_MAX) == INT_MAX`, and `INT_MIN` with `INT_MIN`.
2. **low_bits_mask** (shift). Goal: return a mask of the lowest `n` bits for `n` from 0 to 32. Hint: handle `n >= 32` before the shift. Test: masks for 0, 8, 31, 32.
3. **first_char_or_default** (null). Goal: return the first character as an `unsigned char` value, or `dflt` for `NULL`. Hint: test the pointer first. Test: `"abc"`, `""`, `NULL`.
4. **checked_lookup** (bounds). Goal: return `-1` for index 8 or more. Hint: the table has 8 entries. Test: indexes 0, 7, 8, 1000.
5. **read_u32_le** (alignment and aliasing). Goal: read a 32-bit little-endian value at any offset. Hint: combine four bytes with shifts, and cast each byte to `uint32_t` first. Test: offsets 0, 1, 3 of a counter buffer.
6. **mean_of** (division by zero and overflow). Goal: return 0 for no values, and do not overflow when you add. Hint: use an `int64_t` sum. Test: `{2,4,9}`, `n == 0`, and `NULL` with `n == 0`.
7. **double_to_int_saturating** (float conversion). Goal: return `INT_MAX` or `INT_MIN` when the value is out of range, and `0` for NaN. Hint: test with `isnan` and compare against `(double)INT_MAX`. Test: 3.9, -3.9, 1e20, -1e20, NaN.
8. **checksum7** (VLA). Goal: sum the low 7 bits of each byte, then keep the low 7 bits. Hint: you do not need the copy, so remove the VLA. Test: empty input and three bytes.

## Run the tests

```sh
cd solution && make test
```

Expected result for `solution/`: `8 passed, 0 failed`. For `project/` at the start, the result is `0 passed, 8 failed`, with UBSan messages. Each test runs in its own child process. One UB abort does not hide the other tests.

## Common mistakes

- You think "it works on my machine" means "it is correct". A different compiler or flag can break it.
- You test for overflow after the overflow. `if (a + b < a)` is itself UB for signed `a` and `b`.
- You cast a `char *` buffer to `uint32_t *` for parsing. Use byte assembly or `memcpy` instead.
- You use `-fwrapv` or `-fno-strict-aliasing` to hide the bug instead of fixing it.
- You use `memcpy` with a `NULL` pointer and size 0.
- You expect UBSan to find uninitialized reads. It does not. Use MSan or `valgrind`.

## Going further

- Add `-fsanitize=pointer-overflow` and write a function that triggers it.
- Write a function that reads an uninitialized `int`. Find it with `valgrind`, and then with clang MSan.
- Compile `demo/optimizer.c` with `clang -O2`, and compare the output with gcc.
- Replace the VLA in your own code with `malloc` and a size check. Test the failure path.

## Verification status

Run on this machine, from `solution/` and `project/` of this module:

- `make test` in `solution/` with gcc 14.2.0 (UBSan, `-O1`, `-fno-sanitize-recover=all`): `8 passed, 0 failed`. PASSED.
- `make asan` in `solution/` with gcc 14.2.0: `8 passed, 0 failed`. PASSED.
- `make test` in `project/` with gcc 14.2.0: `0 passed, 8 failed`, each failure with a UBSan message. As expected for the starter.
- `make run` in `demo/` with gcc 14.2.0: output as in section 15. PASSED.
- Same demo with clang 19.1.7 at `-O2`: `will_not_overflow(INT_MAX) = 1`, `set_and_read via cast alias = 1`.
- NOT RUN: `-fsanitize=memory` (needs a clang MSan runtime that this machine has not been checked for), the `valgrind` exercise, and any check of C2y papers beyond the listed pages.
- Clause numbers in this file for C17 are from memory of ISO/IEC 9899:2018 and from cppreference. NOT CHECKED against the N3220 text. Read the clause names instead.

## Sources

- https://en.cppreference.com/w/c/language/behavior (checked: definitions of undefined, unspecified, implementation-defined; examples of signed overflow, null, `_Bool`).
- https://en.cppreference.com/w/c/language/object (checked: effective type, strict aliasing rules, alignment).
- https://gcc.gnu.org/onlinedocs/gcc/Instrumentation-Options.html (checked: UBSan sub-options; `float-cast-overflow` is not in `undefined`; `-fno-sanitize-recover`).
- https://gcc.gnu.org/onlinedocs/gcc/Code-Gen-Options.html (named for `-fwrapv`; not fetched here).
- https://gcc.gnu.org/projects/c-status.html (checked: `nullptr` GCC 13, `<stdckdint.h>` GCC 14).
- https://clang.llvm.org/c_status.html (checked: `nullptr` clang 17, `<stdckdint.h>` clang 18).
- https://www.open-std.org/jtc1/sc22/wg14/ and https://www.open-std.org/jtc1/sc22/wg14/www/projects (checked: C23 is published as ISO/IEC 9899:2024, C2y is a draft; N3220 is the C23 working draft).
- ISO/IEC 9899:2018 (C17) clauses 3.4, 6.2.4, 6.3.1.4, 6.5, Annex J: cited from memory, not fetched.
- Erroneous behavior in C++26 and the pointer provenance technical specification: mentioned from memory, NOT checked.
- Content without a source is the author's own design. This includes the project design (eight bugs, fork-per-test harness).
