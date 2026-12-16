# Portable C: Standards, Feature Detection, and Platform Differences

> **Level:** Intermediate · **Time:** 4-6 hours · **Tested with:** ISO C23, C17, and C11; gcc 14.2 and clang 19.1.7 on Linux x86-64 (glibc 2.41)

## What you will build

You build a small portable library, `port`, that runs on Linux, macOS, and Windows. It detects at compile time which C standard and which optional features the compiler has. It has helpers for byte order, aligned memory, path joining, and a counter. The counter uses C11 atomics when they exist. The same tests must pass when you compile in C23, C17, and C11 mode.

## What you will learn

- Read `__STDC_VERSION__` and the optional-feature macros, and name the standard that they show.
- Use feature-test macros and `__has_include` to detect features at compile time.
- Write code that does not depend on the byte order or on unaligned access.
- Allocate aligned memory with the right pair of functions on each platform.
- List the main differences between POSIX and Windows for a C programmer.
- Test one code base in several language modes, and name the C2y items you may see.

## Before you start

### Prerequisites (skills)

- You can write C with functions, pointers, arrays, structs, and the preprocessor (`#include`, `#define`, `#if`).
- You can compile with `gcc` or `clang` and read a `Makefile` with the targets `test` and `clean`.
- You know that a byte has 8 bits on most machines, and that an `int` has a size that depends on the machine.

### Setup

1. Get the tools: `gcc` 14 or `clang` 19, `make`.
2. Open a shell in one of the two folders and run these commands:

```sh
cd solution          # or: cd project
make test            # runs the 8 tests in C23, then C17, then C11 mode (with sanitizers)
make show            # prints what the library detects on this machine
make clean
```

3. To use another compiler, run `make test CC=clang`.
4. In `project/`, `make test` stops at the first failing mode (C23) until you finish the tasks.

## 1. The C standards in one table

ISO C has a new edition every few years. Each edition adds features. Real compilers support editions in part and with options.

| Name | Year | `__STDC_VERSION__` | Compiler option (gcc, clang) |
| --- | --- | --- | --- |
| C89 / C90 | 1989 / 1990 | not defined | `-std=c89` |
| C95 (Amendment 1) | 1995 | `199409L` | `-std=iso9899:199409` |
| C99 | 1999 | `199901L` | `-std=c99` |
| C11 | 2011 | `201112L` | `-std=c11` |
| C17 (a bug-fix edition) | 2018 | `201710L` | `-std=c17` |
| C23 | 2024 | `202311L` | `-std=c23` |

Facts to remember:
- `-std=c23` is the final name. Older compilers know it as `-std=c2x`. `-std=gnu23` adds the compiler extensions (see section 4).
- gcc 14.2 defines `__STDC_VERSION__` as `202000L` with `-std=c23`, not `202311L`. clang 19.1.7 defines `202311L`. (I ran both.) Test for `>= 202000L` if you need to accept both. A check with `== 202311L` fails on gcc 14.
- C17 added no new features. It fixed defects of C11. The only change you see is the number `201710L`.
- A compiler that does not define `__STDC_VERSION__` is C89 mode.
- `__STDC__` is 1 when the compiler follows ISO C. `__STDC_HOSTED__` is 1 for a normal system with a full library, and 0 for a freestanding system (an embedded system with a small library).

```c
#if !defined(__STDC_VERSION__)
#define MY_STD 1989
#elif __STDC_VERSION__ >= 202000L
#define MY_STD 2023
#elif __STDC_VERSION__ >= 201112L
#define MY_STD 2011
#endif
```

## 2. Task 1: name the standard

`port_std_name(long version)` maps a value of `__STDC_VERSION__` to a name. Use `>=` comparisons from the newest to the oldest. Then new unknown values (a later draft) fall into the newest known name.

```c
const char *port_std_name(long version)
{
    if (version >= 202000L) return "C23";
    if (version >= 201710L) return "C17";
    /* ... */
    return "C89";
}
```

The value `201112L` is C11. The value `202000L` is a draft of C23 (this is what `-std=c2x` gave from gcc 9 to gcc 13, and gcc 14 still uses it for `-std=c23`).

## 3. Optional features: the `__STDC_NO_*__` macros

Since C11, some features are optional. A compiler that lacks the feature defines a macro.

| Feature | Header | "not supported" macro | Standard |
| --- | --- | --- | --- |
| Atomics (`_Atomic`) | `<stdatomic.h>` | `__STDC_NO_ATOMICS__` | C11 |
| Threads | `<threads.h>` | `__STDC_NO_THREADS__` | C11 |
| Variable length arrays | none | `__STDC_NO_VLA__` | C11 |
| Complex numbers | `<complex.h>` | `__STDC_NO_COMPLEX__` | C11 |
| Bounds-checking functions (Annex K) | `<stdio.h>` and others | `__STDC_LIB_EXT1__` is defined when present | C11 |

Rules:
- The macro is defined when the feature is missing, so write `#if !defined(__STDC_NO_ATOMICS__)`. Do not test its value: a compiler may define it with an empty value, and then `#if __STDC_NO_ATOMICS__` is a syntax error.
- Atomics, threads, VLAs, and complex are all required in C99, and became optional in C11. In C23, variably modified types (pointers to VLAs) are required again.
VLAs with automatic storage can still be missing (not confirmed in detail: check the standard text for your use).
- A feature macro does not tell you that the library exists. gcc with an old C library can have `_Atomic` but no `<threads.h>`. Also test with `__has_include(<threads.h>)`.
- Annex K (`strcpy_s` and the like) is optional and glibc does not implement it. MSVC has its own, different versions of these functions. Do not depend on Annex K for portable code.
- In C11 mode, the C library of the system gives the header. glibc has `<threads.h>` since 2.28. macOS has no `<threads.h>`. This is why the check is `__has_include`.

## 4. Feature-test macros and strict mode

The standard library of C knows only ISO C names. POSIX and system names (`clock_gettime`, `strdup` before C23, `fileno`) are hidden when you compile with `-std=c23`. The reason: a program in strict mode must be able to use the name `fileno` for its own function.

You ask for more names with a feature-test macro. Define it before the first `#include`, in the source file or with `-D`.

| Macro | Effect |
| --- | --- |
| `_POSIX_C_SOURCE 200809L` | POSIX.1-2008 (for example `clock_gettime`, `nanosleep`, `fileno`) |
| `_XOPEN_SOURCE 700` | POSIX plus X/Open extensions |
| `_DEFAULT_SOURCE` | glibc defaults: BSD and POSIX names |
| `_GNU_SOURCE` | everything in glibc, including non-portable names |
| `__STDC_WANT_LIB_EXT1__ 1` | ask for Annex K, if the library has it |

```c
#define _POSIX_C_SOURCE 200809L
#include <time.h>
```

`-std=gnu23` is the same as `-std=c23` with `_DEFAULT_SOURCE` and compiler extensions on. Many projects use `gnu` modes without knowing it. A good portability test compiles with the strict `-std=c11 -Wpedantic`. Ask for names only with feature-test macros.

Do not define `_GNU_SOURCE` just to make an error go away. Find the one function that you need and look up which macro it needs (`man 7 feature_test_macros`).

## 5. Compile-time detection tools

Preprocessor tools to know:
- `defined(NAME)`: is the macro defined?
- `__has_include(<header>)`: is the header available? Standard since C23; gcc and clang support it in older modes as an extension. Guard it with `#ifdef __has_include` because a very old compiler gives a syntax error.
- `__has_c_attribute(nodiscard)`: is the `[[nodiscard]]` attribute supported? Standard since C23.
- `__has_builtin(x)`, `__has_attribute(x)`: compiler-specific (gcc 10+, clang).
- `__has_embed` and `#embed`: C23 file embedding (not used in this module).
- `#elifdef` and `#elifndef`: C23.

```c
#if defined(__has_include)
#  if __has_include(<threads.h>)
#    define HAVE_THREADS 1
#  endif
#endif
```

Why the two nested `#if`? A compiler without `__has_include` still parses `__has_include(<threads.h>)` in the same `#if` line. That can be a syntax error. Nest it.

A subtle fault that this module's library had during development: `__has_c_attribute(nodiscard)` is true in `-std=c11` mode in gcc and clang too.
The syntax `[[nodiscard]]` then gives a `-Wpedantic` warning, because double-bracket attributes are C23.
The fix is to test the language version as well:

```c
#if defined(__has_c_attribute) && PORT_STDC_VERSION >= 202000L
#  if __has_c_attribute(nodiscard)
#    define PORT_NODISCARD [[nodiscard]]
#  endif
#endif
#ifndef PORT_NODISCARD
#  ifdef __GNUC__
#    define PORT_NODISCARD __attribute__((warn_unused_result))
#  else
#    define PORT_NODISCARD
#  endif
#endif
```

The `#if` line with `&&` is safe here, because the second part `PORT_STDC_VERSION >= 202000L` is plain arithmetic. The `__has_c_attribute(nodiscard)` call is in the nested line.

For a bigger project you have two more ways to detect a feature:
- A build-time probe: the `Makefile` or `configure` script compiles a tiny program and sets `-DHAVE_X` when it works. (The `Makefile` pattern: `$(shell printf '...' | $(CC) -x c - -o /dev/null && echo -DHAVE_X)`.)
- A wrapper header (like `port.h`) that gives one name and hides the compiler difference.

Pick the macro tests for language and library features, and probes for functions in the C library.

## 6. Task 6 preview: one report string

The function `port_features(buf, cap)` writes one line, for example:

```
std=C23 atomics=1 threads=1 vla=1 complex=1 endian=little os=posix
```

It returns the length that the full text needs, as `snprintf` does. A caller can call it once with `cap = 0` to learn the size. This is the correct and common C pattern for "write into a caller buffer". Never write past `cap`, and never leave the buffer without a final NUL when `cap > 0`.

## 7. Compilers and extensions

The three main C compilers define their own macros.

| Macro | Compiler |
| --- | --- |
| `__GNUC__` | gcc, and also clang (it pretends to be gcc 4.2) |
| `__clang__` | clang |
| `_MSC_VER` | Microsoft Visual C++ (MSVC) |

Because clang defines `__GNUC__`, test `__clang__` first if the difference matters. Prefer to test a feature (`__has_attribute`, `__has_builtin`) and not the name of the compiler.

Do not use compiler-specific code outside of a small wrapper header. Examples of wrappers: `PORT_NODISCARD` above, an `unreachable` macro, a `DLL_EXPORT` macro (`__declspec(dllexport)` on Windows, `__attribute__((visibility("default")))` on gcc).

C23 made some old extensions standard: `typeof`, `unreachable()` in `<stddef.h>`, `[[attributes]]`, `nullptr`, `constexpr`, `bool` and `true` as keywords, `static_assert` without a message, empty initializer `{}`, binary literals `0b1010`, digit separators `1'000'000`, `#embed`, `<stdbit.h>`, `<stdckdint.h>`.
With `-std=c11` they are errors or extensions.
If your library must work in C11 mode (like `port`), do not use them in its headers.

## 8. Integer types and data models

The size of `int`, `long`, and pointers depends on the platform (the data model).

| Platform | `int` | `long` | `long long` | pointer | model |
| --- | --- | --- | --- | --- | --- |
| Linux, macOS 64-bit | 32 | 64 | 64 | 64 | LP64 |
| Windows 64-bit | 32 | 32 | 64 | 64 | LLP64 |
| Most 32-bit systems | 32 | 32 | 64 | 32 | ILP32 |

So `long` is 64 bits on Linux and 32 bits on Windows. Rules for portable code:
- Use `<stdint.h>` types (`int32_t`, `uint64_t`) when the size is part of the meaning (file formats, network data).
- Use `size_t` for sizes and array indexes, `ptrdiff_t` for differences, `uintptr_t` to hold a pointer as an integer.
- Print them with the macros of `<inttypes.h>` (`PRId64`, `PRIu32`) and `%zu` for `size_t`. Very old MSVC did not know `%zu`.
- `char` can be signed or unsigned. It is signed on x86 and unsigned on many ARM Linux systems. Use `unsigned char` for bytes.
- `wchar_t` is 16 bits on Windows (UTF-16) and 32 bits on Linux. Do not store it in a file.
- Right shift of a negative signed number, and `int` overflow, are not portable (see "undefined behavior" in the standard).
- Check your assumptions at compile time. This library has `static_assert(CHAR_BIT == 8, "this library needs 8-bit bytes");`. In C11 mode the message is required. In C23 it is optional. `static_assert` is a macro in `<assert.h>` before C23 and a keyword in C23.

## 9. Tasks 2 and 3: byte order

Byte order (endianness) is the order of the bytes of a number in memory. On a little-endian machine (x86-64, ARM in normal use) the least significant byte is first. On a big-endian machine, the most significant byte is first. The Internet uses big-endian ("network byte order") for its headers.

The number `0x12345678` in memory:

```
little-endian:  78 56 34 12
big-endian:     12 34 56 78
```

Two things to do for portable code:
1. **File and network data:** read and write numbers byte by byte, with shifts. This code does not depend on the byte order of the machine, because shifts act on values and not on memory.
2. **Never cast a byte pointer to `uint32_t *`.** It breaks alignment rules and the aliasing rules (undefined behavior). Use `memcpy` or the byte code.

```c
uint32_t port_load_be32(const unsigned char *p)
{
    return (uint32_t)p[3] | (uint32_t)p[2] << 8 | (uint32_t)p[1] << 16 | (uint32_t)p[0] << 24;
}

void port_store_be32(unsigned char *p, uint32_t v)
{
    p[0] = (unsigned char)(v >> 24);
    p[1] = (unsigned char)(v >> 16);
    p[2] = (unsigned char)(v >> 8);
    p[3] = (unsigned char)v;
}
```

Cast each byte to `uint32_t` before the shift. Without it, `p[3] << 24` promotes to `int` and a value above 127 shifted by 24 overflows a signed `int` (undefined behavior). Modern compilers turn the byte loads into one load and one `bswap` instruction at `-O2`.

Find the byte order of the host (task 3):
- Compile time: `__BYTE_ORDER__ == __ORDER_LITTLE_ENDIAN__` (gcc, clang). In C23, `<stdbit.h>` has `__STDC_ENDIAN_NATIVE__` compared to `__STDC_ENDIAN_LITTLE__` and `__STDC_ENDIAN_BIG__`. (I ran this with gcc 14.2 and glibc 2.41. An older C library may not have `<stdbit.h>`.)
- Run time: look at the first byte of the value 1 with `memcpy`.

```c
const uint32_t one = 1;
unsigned char first;
memcpy(&first, &one, 1);
bool little = (first == 1);
```

Reading the bytes of an object through `unsigned char *` is allowed. `memcpy` is the safe way to see the bytes of any object.

The byte swap `port_bswap32` swaps four bytes. It is useful only when you must change the order of a number that you already hold. Use shifts and masks:

```c
(v >> 24) | ((v >> 8) & 0x0000FF00u) | ((v << 8) & 0x00FF0000u) | (v << 24)
```

gcc and clang have `__builtin_bswap32`; MSVC has `_byteswap_ulong`. POSIX has `htonl` and `ntohl` in `<arpa/inet.h>` (Windows: `<winsock2.h>`). The mixed-endian and 16-bit-byte machines are very rare. The `static_assert` on `CHAR_BIT` documents that this library does not support them.

## 10. Task 4 and 5: alignment

An object of type `T` must have an address that is a multiple of `alignof(T)`. Many CPUs fault on a wrong address, and others are slow.

- C11 gives `_Alignof(T)` and `_Alignas(n)`. The header `<stdalign.h>` defines the lower-case names `alignof` and `alignas`. In C23 they are keywords.
- `max_align_t` (in `<stddef.h>`) is a type with the largest normal alignment. `malloc` returns memory that fits it.
- `alignas(64) unsigned char buf[128];` puts `buf` on a 64-byte boundary. Use this for cache lines or SIMD loads.
- A struct has padding between members so that each member is aligned. `sizeof(struct)` is a multiple of its own alignment.

```c
#include <stdalign.h>
alignas(64) unsigned char buf[128];
static_assert(alignof(max_align_t) >= alignof(long long), "alignment");
```

Round a value up to a multiple of a power of two with a mask:

```c
size_t port_align_up(size_t value, size_t align)
{
    return (value + align - 1) & ~(align - 1);   /* align must be a power of two */
}
```

A power of two has one bit set, so `x != 0 && (x & (x - 1)) == 0` is the test. The full function must check for overflow of `value + align - 1`, and return 0 for bad input (task 4). Also write `port_is_aligned`, with `(uintptr_t)p & (align - 1)`.

Aligned allocation (task 5):
- C11: `void *aligned_alloc(size_t alignment, size_t size)` in `<stdlib.h>`. The `size` must be a multiple of `alignment`. If it is not, the behavior is not what you want: glibc accepts it, but some other libraries return NULL. Always round the size up first.
- POSIX: `posix_memalign`. Windows: `_aligned_malloc(size, align)` and **`_aligned_free`**. MSVC does not have `aligned_alloc`, and its `free` must not be used on `_aligned_malloc` memory.
- Free memory from `aligned_alloc` with `free`.

This is why the library has the pair `port_aligned_alloc` and `port_aligned_free`: the caller does not know which free function to call.
This design is the usual way to hide a platform difference. It uses one pair of functions, and the `#if` is inside the library.

```c
void *port_aligned_alloc(size_t align, size_t size)
{
    if (!is_power_of_two(align) || size == 0) return NULL;
    if (align < sizeof(void *)) align = sizeof(void *);
    size_t rounded = port_align_up(size, align);
    if (rounded == 0) return NULL;      /* overflow */
    return aligned_alloc(align, rounded);
}
```

Unaligned data from a file or network: copy it with `memcpy` into an aligned variable. Do not read it through a cast pointer.
On x86 the cast often works. On ARM, MIPS, and others it can crash. The compiler can also break it at `-O2`.

## 11. Atomics and threads as optional features

`port_counter` is given. It uses `_Atomic long` and `atomic_fetch_add` when `PORT_HAS_ATOMICS` is 1, and a plain `volatile long` when not. The plain version is NOT thread-safe. It is a fallback for a single-threaded build. A real library must say this in its documentation, or use a mutex fallback.

```c
#if PORT_HAS_ATOMICS
#include <stdatomic.h>
typedef struct { _Atomic long value; } port_counter;
#else
typedef struct { volatile long value; } port_counter;
#endif
```

Facts:
- `volatile` is not a synchronization tool in C. It stops the compiler from removing accesses (needed for hardware registers). It does not make an operation atomic.
- With `<threads.h>` you get `thrd_create`, `thrd_join`, `mtx_lock`. It is part of C11, but not every platform has it: macOS has no `<threads.h>`, and for old Windows toolchains you use Win32 threads. The wide-spread portable choice is POSIX threads (`<pthread.h>`).
Add Win32 threads in a thin wrapper.
- The test `test_counter_threads` starts 4 threads that add 20000 each. The result must be exactly 80000. It runs only if `PORT_HAS_THREADS` and `PORT_HAS_ATOMICS` are 1.
- On gcc and glibc 2.41 you do not need `-pthread` for `<threads.h>` (glibc 2.34 merged the thread library into the C library). On older systems add `-pthread`. (not confirmed for all versions)

## 12. POSIX and Windows

A short list of the differences that hurt most:

| Topic | POSIX (Linux, macOS, BSD) | Windows |
| --- | --- | --- |
| Path separator | `/` | `\` (and most API calls also accept `/`) |
| Line ending in text files | `\n` | `\r\n` in text mode |
| File open for binary | `"rb"` works, same as `"r"` | `"rb"` is required, or the bytes change |
| Process creation | `fork`, `exec` | `CreateProcess` |
| Threads | `pthread_*` | Win32 threads, or `<threads.h>` on a new toolchain |
| Time | `clock_gettime(CLOCK_MONOTONIC)` | `QueryPerformanceCounter` |
| Sleep | `nanosleep` | `Sleep(ms)` |
| Dynamic libraries | `dlopen`, `.so`, `.dylib` | `LoadLibrary`, `.dll`, and `__declspec(dllexport)` |
| `ssize_t`, `<unistd.h>` | present | not present |
| Wide char | 32-bit `wchar_t` | 16-bit `wchar_t` |
| Long | 64-bit on 64-bit systems | 32-bit |
| Headers | `<sys/types.h>`, `<unistd.h>` | `<windows.h>`, `<io.h>` |

Detect the platform with macros: `_WIN32` (also on 64-bit Windows), `__linux__`, `__APPLE__`, `__unix__`. `__unix__` is not defined on macOS, so test `__APPLE__` as well (as `port.h` does).

Text-mode example: in `fopen("data.bin", "r")` on Windows, the bytes `0x0D 0x0A` become `0x0A`, and the byte `0x1A` can end the file. Always use `"rb"` and `"wb"` for binary data.

Microsoft Visual C++ and the C standard (not confirmed in every detail, check the Microsoft pages in Sources):
- MSVC has supported C11 and C17 since Visual Studio 2019 version 16.8, with the options `/std:c11` and `/std:c17`.
- MSVC without these options is a C89-like mode with extensions.
- C99 VLAs are not supported. `__STDC_NO_VLA__` is defined. Complex numbers use a different type layout. Do not use `double complex` for code that must build with MSVC.
- C11 atomics and threads came later and with limits (the atomics need `/experimental:c11atomics` in older versions).
- C23 support in MSVC is partial and changes with each release. Test your own build.
- MSVC warns about "unsafe" standard functions like `strcpy` and `fopen` (C4996). Do not define `_CRT_SECURE_NO_WARNINGS` for a whole library without a reason. Fix the use, or write portable code.
- MinGW (gcc for Windows) and clang on Windows follow the GNU rules more than MSVC does. Test with both families if you ship on Windows.

## 13. Task 7: paths

A path joiner is a small and good test of portability. Rules of `port_path_join_sep(out, cap, sep, a, b)`:
- Put exactly one separator between `a` and `b`.
- No separator if `a` or `b` is empty, or `a` already ends with `/` or `\`.
- Remove leading separators of `b` when `a` is not empty (`"a"` and `"/b"` give `"a/b"`).
- Return the length, or `-1` when the result and the NUL do not fit in `cap`. Put `'\0'` in `out[0]` when `cap > 0`, so the caller never reads garbage.

The function takes `sep` as an argument so that the tests can check the Windows rule on Linux. `port_path_join` passes `PORT_PATH_SEP`, the separator of the platform.
This pattern puts the platform choice in a default argument of a testable core. It lets you test platform logic on one machine.

Security note: joining paths does not make a path safe. A `b` with `..` still escapes the folder. Check the result against the base folder in code that reads untrusted names.

## 14. C2y preview (draft items)

C2y is the working name of the edition after C23. The compiler value is `__STDC_VERSION__ 202400L` in clang 19.1.7 with `-std=c2y` (I ran this). gcc 14.2 has no `-std=c2y` option (it says "unrecognized command-line option").

Items that I remember from WG14 papers. All of them are "not confirmed": read the WG14 documents page before you use any of them.
- `_Countof` (with a `<stdcountof.h>` macro `countof`): the number of elements of an array. I tried `_Countof` with clang 19.1.7 and it was not available there.
- `if` with a declaration: `if (int x = f()) { ... }`. I tried this with clang 19.1.7 `-std=c2y`: not available there (a syntax error).
- A `defer` mechanism (run code at the end of a block): in a Technical Specification (TS) in progress, not part of C23 or of a released standard. Not confirmed.
- Octal prefix `0o`, named loops (`break outer;`), and `_Maxof` / `_Minof` have been in the papers. Not confirmed.
- gcc 15 and a newer clang added `-std=c2y` and some of these items. Not confirmed here: this machine has gcc 14.2 and clang 19.1.7.

Rule for a library: do not use C2y items in a header that others include. If you want them in your own code, hide them behind a `__has_feature`-style check, and keep a C11 or C17 fallback. Give your own macro names, like `PORT_COUNTOF(a)` (`sizeof(a) / sizeof((a)[0])`), and switch the implementation when the feature is detected.

## 15. Test in several language modes

The `Makefile` of this module builds the same tests in three modes:

```sh
cc -std=c23 -DEXPECT_STD='"C23"' ...
cc -std=c17 -DEXPECT_STD='"C17"' ...
cc -std=c11 -DEXPECT_STD='"C11"' ...
```

Each build checks that `port_std_name(__STDC_VERSION__)` gives the expected name, so the detection is tested and not assumed. Add `-Wpedantic` to find extensions. A project that must run on many compilers should run its tests in a build matrix: `{gcc, clang, MSVC} x {C11, C17, C23} x {Linux, macOS, Windows}`. This module checks only the first two compilers on Linux. A CI service runs the others. GitHub Actions has `ubuntu`, `macos`, and `windows` runners.

Other checks that find portability faults:
- `-Wpedantic -Wall -Wextra` in strict `-std=c11`.
- UBSan and ASan in the test build (as here).
- A build on a big-endian emulator (`qemu-user` with a `s390x` or `powerpc` cross compiler) for the byte-order code. (Not run here.)
- A 32-bit build: `-m32`, if the 32-bit libraries are installed. (Not run here.)

## Coming from another language

Java has one standard and one virtual machine, so `int` is always 32 bits and the byte order is hidden. Python and JavaScript hide the platform in the same way. In C the compiler, the C library, and the CPU each have choices that your code must detect or avoid.

## Project tasks

Edit only `project/src/port.c`. The tests are in `project/tests/test_main.c`.

1. **Standard name** (`port_std_name`). Goal: map a `__STDC_VERSION__` value to "C23", "C17", "C11", "C99", "C95", or "C89". Hint: `>=` from the newest; 202000L and above is C23. Test: `test_std_name`, including the value from your own compiler against `EXPECT_STD`.
2. **Load and store** (`port_load_le32`, `port_load_be32`, `port_store_be32`). Goal: byte-by-byte conversion that does not depend on the host. Hint: cast each byte to `uint32_t` before shifting. Test: `test_load_store`, with values that have the top bit set.
3. **Host byte order** (`port_host_is_little_endian`, `port_bswap32`). Goal: use `PORT_ENDIAN_KNOWN` and `PORT_LITTLE_ENDIAN` if set, else `memcpy`; swap four bytes. Test: `test_host_endian`, which also checks that swapping twice gives the same value.
4. **Alignment arithmetic** (`port_align_up`, `port_is_aligned`). Goal: handle a power-of-two `align`; return 0 or false for bad input and for overflow. Test: `test_alignment` (first half).
5. **Aligned allocation** (`port_aligned_alloc`, the non-Windows branch). Goal: validate, round the size, call `aligned_alloc`. Test: `test_alignment` (second half) checks alignments 1 to 4096, writes to the memory, and checks the error cases.
6. **Feature string** (`port_features`). Goal: the line in section 6, with `snprintf`. Test: `test_features` checks each part, the return value for a small buffer (the text is cut and ends with NUL), and a call with `NULL` and `0`.
7. **Path join** (`port_path_join_sep`). Goal: the rules of section 13. Test: `test_path_join`, with both `/` and `\` as separator and small buffers.

The tests `test_counter` and `test_counter_threads` check the given `port_counter` code. They pass in the starter.

## Run the tests

```sh
cd solution
make test
```

Expected result: three lines `8 passed, 0 failed`, one for each of C23, C17, and C11. In `project/` the starter gives `2 passed, 6 failed` in C23 mode until you finish the tasks.

## Common mistakes

- Testing `__STDC_VERSION__ == 202311L`. gcc 14 reports `202000L` for `-std=c23`.
- Writing `#if __STDC_NO_THREADS__` and not `#if !defined(__STDC_NO_THREADS__)`.
- Using `-std=gnu11` in development, and then finding that the code fails with `-std=c11` or with MSVC.
- Reading a number from a byte buffer with a pointer cast, or with `memcpy` and no check of the byte order of the file format.
- Calling `free` on memory from `_aligned_malloc`, or `_aligned_free` on memory from `aligned_alloc`.
- Passing a `size` to `aligned_alloc` that is not a multiple of the alignment.
- Opening a binary file with `"r"` on Windows.
- Shifting a `uint8_t` by 24 without a cast to `uint32_t`.

## Going further

1. Add `port_load_le64` and `port_store_le64`. Test them on the values `0x0102030405060708` and `0xFFFFFFFFFFFFFFFF`.
2. Add a `port_sleep_ms` that uses `nanosleep` on POSIX and `Sleep` on Windows. Write the Windows branch and note that you did not run it.
3. Compile the tests with `-m32` (if you have the 32-bit libraries) and with `clang --target` for another CPU. Record what breaks.
4. Add a macro `PORT_COUNTOF` and a test. Then replace the body with `_Countof` under a feature check, when your compiler has it.

## Verification status

Run in `solution/` on Linux x86-64, glibc 2.41:
- `make test` (gcc 14.2): three runs, each `8 passed, 0 failed`: C23, C17, C11. No compiler warnings with `-Wall -Wextra -Wpedantic`.
- `make test CC=clang` (clang 19.1.7): three runs, each `8 passed, 0 failed`, no warnings.
- `make show`: prints `std=C23 atomics=1 threads=1 vla=1 complex=1 endian=little os=posix`.
- `gcc -std=c23 -dM -E`: `__STDC_VERSION__` is `202000L`. `clang -std=c23`: `202311L`. `gcc -std=c17`: `201710L`. `gcc -std=c11`: `201112L`. `gcc -std=c99`: `199901L`. `gcc -std=c89`: not defined.
- `clang -std=c2y -dM -E`: `__STDC_VERSION__` is `202400L`. `_Countof` and `if (int x = f())` were rejected by clang 19.1.7.
- `<stdbit.h>` with `__STDC_ENDIAN_NATIVE__` compiled and ran with gcc 14.2.
- In `project/`: the code compiles in C23, C17, and C11 mode without warnings. `make test-c23` gives `2 passed, 6 failed`.

NOT RUN: Windows branch of `port_aligned_alloc` (`_aligned_malloc`), `PORT_WINDOWS` paths, any MSVC or MinGW build (no Windows toolchain here). NOT RUN: macOS build. NOT RUN: big-endian build (no cross compiler or `qemu-user`). NOT RUN: `-m32` build. NOT RUN: any C2y feature (clang 19.1.7 and gcc 14.2 lack them). The statements on MSVC support and on C2y papers come from memory and are marked "not confirmed".

## Sources

Sources listed, not re-read for this module. Items marked "not confirmed" come from my own knowledge.
- ISO C23 working draft N3220 (`__STDC_VERSION__`, 6.10.10 predefined macros; `__has_include`, `__has_c_attribute`; `<stdbit.h>`; `alignas`; `static_assert`): https://www.open-std.org/jtc1/sc22/wg14/www/docs/n3220.pdf. Cited for: the macro values, the optional features, and the C23 keywords.
- WG14 documents (C2y papers: `_Countof`, `if` declarations, `defer`, and others; all "not confirmed"): https://www.open-std.org/jtc1/sc22/wg14/www/docs/ and https://www.open-std.org/jtc1/sc22/wg14/. Cited for: the C2y items in section 14.
- C status in GCC: https://gcc.gnu.org/projects/c-status.html. Cited for: the gcc support status of C standards.
- C status in Clang: https://clang.llvm.org/c_status.html. Cited for: the clang support status of C standards.
- GCC predefined macros and `-std` options: https://gcc.gnu.org/onlinedocs/cpp/Predefined-Macros.html and https://gcc.gnu.org/onlinedocs/gcc/C-Dialect-Options.html. Cited for: the predefined macros and the `-std` options.
- GCC `__has_include` and `__has_c_attribute`: https://gcc.gnu.org/onlinedocs/cpp/_005f_005fhas_005finclude.html and https://gcc.gnu.org/onlinedocs/cpp/_005f_005fhas_005fc_005fattribute.html. Cited for: the `__has_include` and `__has_c_attribute` rules in section 5.
- Feature-test macros in glibc: https://man7.org/linux/man-pages/man7/feature_test_macros.7.html. Cited for: the feature-test macros in section 4.
- `aligned_alloc`: https://en.cppreference.com/w/c/memory/aligned_alloc. Cited for: the `aligned_alloc` rules in section 10.
- `alignas` and `alignof`: https://en.cppreference.com/w/c/language/_Alignas. Cited for: the alignment keywords in section 10.
- Predefined macros and optional features: https://en.cppreference.com/w/c/preprocessor/conditional and https://en.cppreference.com/w/c/language/behavior (optional features: not confirmed). Cited for: the conditional compilation rules in section 3.
- `<stdatomic.h>` and `<threads.h>`: https://en.cppreference.com/w/c/atomic and https://en.cppreference.com/w/c/thread. Cited for: the atomics and threads facts in section 11.
- `<stdbit.h>`: https://en.cppreference.com/w/c/numeric/bit. Cited for: the endianness macros in section 9.
- SEI CERT C Coding Standard (INT, EXP36-C alignment, and portability rules): https://wiki.sei.cmu.edu/confluence/display/c. Cited for: the integer and alignment rules in sections 8 and 10.
- MSVC C11 and C17 support (not confirmed in detail): https://learn.microsoft.com/en-us/cpp/overview/install-c17-support and https://learn.microsoft.com/en-us/cpp/c-language/ (not re-read). Cited for: the MSVC C support in section 12.
- MSVC `_aligned_malloc`: https://learn.microsoft.com/en-us/cpp/c-runtime-library/reference/aligned-malloc. Cited for: the Windows aligned allocation in section 10.
- POSIX.1-2008 (`clock_gettime`, `posix_memalign`): https://pubs.opengroup.org/onlinepubs/9699919799/. Cited for: the POSIX functions in sections 10 and 12.
- The version values of gcc 14.2, clang 19.1.7, and the C2y test results are from my own runs on this machine.

Content without a source is the author's own design.
