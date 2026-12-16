# The C Preprocessor and Macros: A Compile-Time Logger

> **Level:** Intermediate · **Time:** 5-7 hours · **Tested with:** ISO C23; GCC 14.2.0 and Clang 19.1.7 (`-std=c23`)

## Before you start

- You can compile a multi-line C program and read compiler warnings.
- You can write a function that takes a format string and extra arguments, and you know what `printf` does with them.
- You can use `make` to run a build command.
- Recap: the preprocessor is the first build stage. It works on text. It sees `#include`, `#define`, `#if` and comments before the compiler checks the C rules. `gcc -E file.c` shows its output.


## What you will build
You build a small logging library. Four macros (`LOG_ERROR`, `LOG_WARN`, `LOG_INFO`, `LOG_DEBUG`) print a line with the level, the file, the line number and the function name. The build sets the level with `-DLOG_LEVEL=n`. Disabled levels cost nothing and do not evaluate their arguments. The macros accept zero extra arguments, with `__VA_OPT__` (C23). You also write a header of utility macros (`ARRAY_LEN`, `STR`, `CONCAT`, `SWAP`, `MAX`, `BIT`).


## What you will learn
- Write object-like and function-like macros with correct parentheses.
- Explain why a macro can evaluate an argument two times and how to avoid it.
- Use `#`, `##`, `__VA_ARGS__` and `__VA_OPT__`.
- Control the build with conditional compilation and `-D` options.
- Use the predefined macros `__FILE__`, `__LINE__`, `__func__` and `__STDC_VERSION__`.
- Look at the real expansion of a macro with `gcc -E`.
- Decide when to use a macro, a `static inline` function, a `constexpr` object or an enum.


### Setup
You need GCC 13 or newer (or Clang 18) and GNU Make.
```bash
cd project            # or: cd solution
make                  # release build of ./demo (LOG_LEVEL=1: errors and warnings)
make debug            # LOG_LEVEL=3: all levels
make test             # builds and runs three test programs
make asan             # tests with AddressSanitizer + UBSan
make clean
gcc -std=c23 -DLOG_LEVEL=1 -E main.c | tail    # see the macro expansion
```



## 1. What the preprocessor does
- It runs before the compiler. It reads your file, runs the lines that start with `#` (directives), replaces macros, and removes comments. The compiler sees the result.
- It knows nothing about C types, scopes or statements. It works on tokens (words, numbers, symbols, strings).
- Directives: `#include`, `#define`, `#undef`, `#if`, `#ifdef`, `#ifndef`, `#elif`, `#else`, `#endif`, `#elifdef`, `#elifndef` (C23), `#error`, `#warning` (standard in C23), `#line`, `#pragma`, `#embed` (C23).
- A directive must start on its own line. A backslash at the end of a line joins it to the next line.
- See the output: `gcc -std=c23 -E file.c`. Use `-P` to remove the line markers. See all macros that are defined: `gcc -std=c23 -E -dM - < /dev/null`.
- Source: https://en.cppreference.com/w/c/preprocessor


## 2. Object-like macros and constants
```c
#define MAX_USERS 100
#define PI 3.14159265358979
#define GREETING "hello"
```
- The preprocessor replaces each use of the name with the replacement text. There is no type, no scope and no storage.
- A macro name that you do not mean to be replaced still is. A macro named `max` replaces every `max` in a file, even a field name.
- Convention: write macro names in `UPPER_CASE` so they stand out.
- In C23 prefer `constexpr` for a typed constant:
```c
constexpr int MAX_USERS = 100;
constexpr double PI = 3.14159265358979;
```
  It has a type, a scope and a debug symbol. You can use it for an array size or a `case` label in C23.
- Use an `enum` for a set of related integer constants: `enum { LEVEL_ERROR, LEVEL_WARN };`.
- Macros are still needed for: conditional compilation, `__FILE__`/`__LINE__` capture, token pasting, stringizing, and code that must not be a function call.
- Source: https://en.cppreference.com/w/c/preprocessor/replace and https://en.cppreference.com/w/c/language/constexpr


## 3. Function-like macros and parentheses
```c
#define SQUARE(x) x * x               /* WRONG */
SQUARE(1 + 2)                         /* 1 + 2 * 1 + 2 = 5, not 9 */

#define SQUARE(x) ((x) * (x))         /* right */
```
- Rules:
  1. Put every parameter in parentheses wherever it is used.
  2. Put the whole result in parentheses if it is an expression.
  3. Do not put a space between the macro name and `(` in the definition. `#define F (x)` is an object-like macro.
- A macro call is text replacement. It is not a function call. The arguments are not evaluated first.
- Double evaluation: a macro that uses a parameter twice evaluates the argument two times.
```c
#define MAX(a, b) ((a) > (b) ? (a) : (b))
int m = MAX(i++, j);       /* i++ can run twice */
```
- Avoid macros with side-effect arguments. Document that an argument is evaluated more than once.
- GCC and Clang have statement expressions (`({ ... })`) and C23 has `typeof` and `auto`. They let you write a single-evaluation `MAX`, but statement expressions are not standard C and `-Wpedantic` warns. For `MAX` of one known type, a `static inline` function is the better choice:
```c
static inline int max_int(int a, int b) { return a > b ? a : b; }
```
- A macro can have zero parameters: `#define NOW() clock_now()`. Then call it with `()`.
- Macros do not recurse. A macro name inside its own expansion is not expanded again.
- Arguments with a top-level comma need extra parentheses: `MAX((f(1, 2)), 3)`. A comma inside `()` of a call is fine, a comma inside `{}` or `[]` is not protected.
- Source: https://en.cppreference.com/w/c/preprocessor/replace


## 4. The `do { ... } while (0)` idiom
A macro that expands to several statements must work as one statement.
```c
#define SWAP(a, b)                  \
    do {                            \
        typeof(a) swap_tmp_ = (a);  \
        (a) = (b);                  \
        (b) = swap_tmp_;            \
    } while (0)

if (x > y)
    SWAP(x, y);       /* the semicolon belongs to the call */
else
    x = 0;
```
- Without the `do ... while (0)`, a macro of two statements breaks an `if` without braces, and a `{ ... }` block followed by `;` breaks `else`.
- Use an unusual name for the temporary (`swap_tmp_`) so it does not clash with the user's variable. `SWAP(swap_tmp_, y)` would break the macro. A `do` block creates its own scope, so the name is local to it.
- `typeof(a)` is standard in C23 (GCC and Clang had it as an extension before).
- The `LOG_AT` macro uses the same shape and puts the level test inside.


## 5. Stringizing with `#` and pasting with `##`
- `#x` turns the parameter `x` into a string literal, without expanding it first.
- `a ## b` joins two tokens into one.
```c
#define STR_(x) #x
#define STR(x)  STR_(x)          /* two levels: expand first, then stringize */
#define CONCAT_(a, b) a##b
#define CONCAT(a, b)  CONCAT_(a, b)

#define VERSION 3
STR(VERSION)        /* "3" */
STR_(VERSION)       /* "VERSION" */
CONCAT(item_, 7)    /* item_7 */
```
- The two-level pattern is needed because an argument of `#` or `##` is not expanded. The outer macro expands it, then passes the result to the inner one.
- `##` must make a valid token. `CONCAT(1, +)` is an error.
- A common use is to make unique names (`CONCAT(tmp_, __LINE__)`) or to generate functions for several types (see X-macros).
- Source: https://en.cppreference.com/w/c/preprocessor/replace (the `#` and `##` operators)


## 6. Variadic macros, `__VA_ARGS__` and `__VA_OPT__`
```c
#define LOG(fmt, ...) fprintf(stderr, fmt, __VA_ARGS__)
LOG("x=%d\n", 5);     /* fine */
LOG("hello\n");       /* before C23: needs at least one extra argument */
```
- The `...` in a macro parameter list takes any number of arguments. `__VA_ARGS__` is the replacement for them, with commas.
- The problem: with no extra arguments the replacement has a trailing comma, `fprintf(stderr, "hello\n", )`. This is a syntax error.
- Old fix: the GNU extension `, ##__VA_ARGS__` deletes the comma when there are no arguments. It is not standard and `-Wpedantic` warns.
- Standard fix in C23 (and C++20): `__VA_OPT__(content)`. It expands to `content` only if the variable arguments have at least one token. Otherwise it expands to nothing.
```c
#define LOG(fmt, ...) fprintf(stderr, fmt __VA_OPT__(,) __VA_ARGS__)

LOG("x=%d\n", 5);   /* fprintf(stderr, "x=%d\n" , 5) */
LOG("hello\n");     /* fprintf(stderr, "hello\n" ) */
```
- C23 also allows calling a macro `F(a, ...)` with no argument for the `...`: `F(1)`. In C17 and older, GCC with `-Wpedantic` warns that ISO C99 requires at least one argument for the "..." (checked locally with `-std=c17`).
- `__VA_OPT__` is supported in GCC since version 8 (as an extension in older language modes) and in Clang since 6. In C23 mode it is standard. With `-std=c17 -Wpedantic` GCC warns: "__VA_OPT__ is not available until C23" (checked).
- A macro can count its arguments with `__VA_OPT__` and helper macros, but this is advanced.
- Trick used in `LOG_AT`: write `"" fmt` in the call. Adjacent string literals join. If `fmt` is not a string literal, the code does not compile. This forces a literal format string, which makes the compiler able to check it, and stops a format string attack.
- Source: https://gcc.gnu.org/onlinedocs/cpp/Variadic-Macros.html (checked) and https://en.cppreference.com/w/c/preprocessor/replace


## 7. Predefined macros
| Macro | Value |
|-------|-------|
| `__FILE__` | the current source file name as written to the compiler (a string) |
| `__LINE__` | the current line number (an `int` constant) |
| `__func__` | not a macro: a predefined `static const char[]` inside every function with the function name |
| `__DATE__`, `__TIME__` | build date and time (they make builds not reproducible) |
| `__STDC__` | 1 |
| `__STDC_VERSION__` | `202311L` for C23 in a conforming compiler |
| `__STDC_HOSTED__` | 1 for a hosted environment (with an OS), 0 for freestanding |
| `__COUNTER__` | a GCC and Clang extension: 0, 1, 2, ... for each use |
- Checked locally: Clang 19 with `-std=c23` gives `__STDC_VERSION__` as `202311L`. GCC 14.2 with `-std=c23` gives `202000L`. GCC changed it to `202311L` in a later version. Do not test for the exact C23 value; test `>= 202000L`.
- `__FILE__` is the path as given on the command line. In the test build it is `tests/test_logger.c`. GCC has `-fmacro-prefix-map=old=new` to remove build paths for reproducible builds.
- `__LINE__` and `__FILE__` expand where the macro is used, not where it is defined. This is why logging must be a macro and not a function.
- Source: https://en.cppreference.com/w/c/preprocessor/replace (predefined macros) and the local run of `gcc -E -dM`, `clang -E -dM`


## 8. Conditional compilation
```c
#ifndef LOG_LEVEL
#define LOG_LEVEL LOG_LEVEL_WARN
#endif

#if LOG_LEVEL >= LOG_LEVEL_DEBUG
/* debug-only code */
#endif

#if defined(__linux__) && __has_include(<sys/epoll.h>)
#include <sys/epoll.h>
#elifdef __APPLE__
#include <sys/event.h>
#else
#error "no event API for this platform"
#endif
```
- `#if` evaluates an integer constant expression. Names that are not macros count as 0. `#ifdef X` tests only that `X` is defined.
- `defined(X)` and `__has_include(<h>)` can be used inside `#if`. `__has_include` is standard in C23. `__has_embed` tests `#embed` support.
- `#elifdef` and `#elifndef` are new in C23. In `-std=c17` mode GCC 14 reports an error (checked locally).
- `#error "text"` stops the build with a message. `#warning "text"` prints a warning and continues. `#warning` is standard in C23. Before C23, GCC accepts it as an extension (warning with `-Wpedantic`).
- Header guards use this pattern (`#ifndef NAME_H` / `#define NAME_H` / `#endif`).
- Set a macro from the command line: `-DNAME`, `-DNAME=value`. Remove with `-UNAME`.
- Use conditional compilation sparingly. Many `#if` blocks make code hard to read and test. Hide platform differences in one small file.
- Source: https://en.cppreference.com/w/c/preprocessor/conditional


## 9. Compile-time control of a logger
The design of this module's logger:
```c
#define LOG_AT(level, fmt, ...)                                                    \
    do {                                                                           \
        if ((level) <= LOG_LEVEL) {                                                \
            log_write((level), __FILE__, __LINE__, __func__, "" fmt                \
                      __VA_OPT__(,) __VA_ARGS__);                                  \
        }                                                                          \
    } while (0)
```
- `LOG_LEVEL` is a constant, so `if ((level) <= LOG_LEVEL)` is a constant condition. The compiler removes the dead branch at `-O1` or higher, even at `-O0` the call is not executed. The call code stays in the translation unit for type checking, so a wrong format in a disabled `LOG_DEBUG` is still a compile warning.
- The arguments are inside the `if`, so they are not evaluated when the level is off. The test `test_disabled_level_skips_arguments` checks `++calls` is not run.
- The alternative `#define LOG_DEBUG(...) ((void)0)` removes the code completely, but unused variable warnings can appear, and format errors are not found. The first design is safer.
- `log_write` is a function with `[[gnu::format(printf, 5, 6)]]`. This tells GCC and Clang to check the format string against the arguments like `printf`. `5` is the position of the format parameter and `6` the position of the first variable argument.
- `log_write` uses `vfprintf` and `va_list` (`<stdarg.h>`):
```c
va_list args;
va_start(args, fmt);
vfprintf(out, fmt, args);
va_end(args);
```
- `log_set_stream(FILE *)` lets a test capture the output in a `tmpfile()`. A program can send logs to a file.
- Because the macros capture `__FILE__` and `__LINE__`, the line number is where you call `LOG_ERROR`, not where `log_write` is.
- A real logger also needs a timestamp, a thread id and a lock. Add them as functions in `logger.c`, not as macros.


## 10. Testing macros
- A macro cannot be called from a debugger the way a function can. Write small tests that call the macro in real code.
- Test the cases where macros fail: arguments with operators (`MAX(1 + 1, 1 + 2)`), a macro in an `if/else` without braces, zero variadic arguments, expansion of nested macro names (`STR(VERSION)`).
- Compile a test twice with different `-D` values to test both sides of a conditional. In this module `test_logger.c` is built with `-DLOG_LEVEL=3` and with `-DLOG_LEVEL=1`. The same file checks each side with `#if`.
- Look at the real expansion with `gcc -E`. Many macro bugs are obvious when you read the output.


## 11. Other directives
- `#pragma once` is a non-standard header guard that every common compiler supports.
- `#pragma GCC diagnostic push` / `ignored "-Wxxx"` / `pop` turns a warning off for a few lines. Use it rarely.
- `_Pragma("...")` is the operator form of `#pragma`, so a macro can produce a pragma.
- `#line 100 "file.c"` changes `__LINE__` and `__FILE__`. Code generators use it.
- `#embed` (C23) includes the bytes of a file as a list of integers. GCC supports it from version 15, Clang from 19.
- `#include` with a macro: `#include STR(config_)...` is rare and tricky. Avoid.
- Source: https://gcc.gnu.org/onlinedocs/cpp/Pragmas.html (not fetched)


## 12. Macro pitfalls: a checklist
- Parenthesize parameters and the whole expression.
- Evaluate each argument once, or document it.
- Do not use a name that is a keyword or a standard library name (`#define bool int` breaks code).
- Do not end a macro that is used as a statement with `;`. The caller writes it.
- Use unique temporary names inside block macros.
- Do not use a macro where a function, `static inline`, `constexpr` or `enum` works.
- A multiline macro must have a backslash on each line except the last, with no trailing space after the backslash.
- Macro arguments are split on commas. `MAX(a, b, c)` is an error (too many arguments).
- `#undef NAME` removes a macro. Use it to limit a macro to a region of a file.
- Beware of macro names that collide with identifiers in headers you include (for example `min`, `max`, `ERROR`).


## Coming from another language
- Java, Go: there is no preprocessor. Go uses build tags for conditional compilation. The C macro system works on text, not on syntax trees.
- Rust: `macro_rules!` works on syntax and is hygienic. C macros are not hygienic: names in the macro can clash with names at the call site.
- Python, JavaScript: there is no compile step. A C macro is closest to a code generator that runs before the compiler.


## Project tasks
1. Levels (`TODO(1)` in `logger.h`). Define the four level numbers and the default `LOG_LEVEL`. Hint: guard the default with `#ifndef LOG_LEVEL` so `-DLOG_LEVEL=3` wins. Tests: all of `test_logger.c` (the level checks only work with the right numbers).
2. Log macros (`TODO(2)` in `logger.h`). Write `LOG_AT` and the four wrappers with `__VA_OPT__`. Hints: wrap in `do { } while (0)`; test the level inside; use `"" fmt`. Tests: zero extra arguments, format arguments, line number, level filter, disabled arguments not evaluated, `if/else` without braces.
3. `log_write` (`TODO(3)` in `logger.c`). Print the prefix and the message and a newline. Hint: `va_start`, `vfprintf`, `va_end`. Tests: the same tests check the exact text.
4. Utility macros (`TODO(4)` in `util_macros.h`). Write `ARRAY_LEN`, `STR`, `CONCAT`, `SWAP`, `MAX`, `BIT`. Tests: `test_macros.c` checks arrays, nested expansion, doubles, operator precedence and `if/else` use.
5. Read the expansion (no TODO). Run `gcc -std=c23 -DLOG_LEVEL=1 -E main.c | tail` and find where each message went. Run the same with `-DLOG_LEVEL=3`.


## Run the tests
```bash
cd solution
make test
```
Expected output for `solution/`:
```
13 passed, 0 failed (LOG_LEVEL=3)
14 passed, 0 failed (LOG_LEVEL=1)
19 passed, 0 failed
```
`make asan` gives the same counts. In `project/` the first test program fails (`1 passed, 12 failed (LOG_LEVEL=3)`), and `make` stops there.


## Common mistakes
- You write `#define SQUARE(x) x * x` without parentheses.
- You use a macro argument twice and pass `i++`.
- You write `, ##__VA_ARGS__` and get a `-Wpedantic` warning. Use `__VA_OPT__(,)`.
- You forget the two-level pattern for `STR` and get `"VERSION"` instead of `"3"`.
- You end a macro with a semicolon and break an `if/else`.
- You put a space after the backslash in a multiline macro.
- You define `LOG_LEVEL` without `#ifndef` and get a "redefined" warning with `-DLOG_LEVEL=3`.


## Going further
- Add `LOG_ENABLED(level)` that tests the level at compile time, and use it to wrap an expensive debug dump.
- Add a runtime level in `logger.c` (`log_set_level`) on top of the compile-time level and test both.
- Write a macro `ASSERT_MSG(cond, fmt, ...)` that logs and calls `abort()`.
- Use `-fmacro-prefix-map` to remove your build directory from `__FILE__` and check the output.


## Verification status
Run on 2026-12-14 with GCC 14.2.0 and Clang 19.1.7 (Debian):
- `cd solution && make test`: `13 passed, 0 failed (LOG_LEVEL=3)`, `14 passed, 0 failed (LOG_LEVEL=1)`, `19 passed, 0 failed`; no warnings.
- `cd solution && make asan`: same counts, no sanitizer report.
- `cd solution && make release && ./demo`: prints the ERROR and WARN lines. `make debug -B && ./demo`: prints all four levels.
- `clang -std=c23 -Wall -Wextra -Wpedantic -DLOG_LEVEL=3 -c solution/main.c`: no warnings.
- `gcc -std=c23 -Wformat=2 -c solution/logger.c`: no warnings.
- `gcc -std=c23 -E` with a test file: `F(1)` with zero variadic arguments works; `-std=c17 -Wpedantic` warns about `__VA_OPT__`, zero variadic arguments, and `#warning`, and reports an error for `#elifdef`.
- `cd project && make test`: builds; the first test program fails as designed.
- `diff -r solution/tests project/tests`: identical.
- This fixes the old pedantic warning on zero variadic arguments in this module: `LOG_ERROR("text")` compiles with `-Wpedantic` in `-std=c23` mode.
- NOT RUN: GCC 15, Clang 20, a Windows or macOS compiler.
- NOT CHECKED against a source: the version in which Clang added `__VA_OPT__` (6) and `#embed` support (19), and the GCC version that changed `__STDC_VERSION__` for C23.


## Sources
Checked with WebFetch on 2026-12-14:
- https://gcc.gnu.org/onlinedocs/cpp/Variadic-Macros.html: `__VA_OPT__` semantics, `##__VA_ARGS__` GNU extension, zero-argument case.
- https://gcc.gnu.org/projects/c-status.html: `__VA_OPT__` supported since GCC 8; `#embed` since GCC 15.
- https://en.cppreference.com/w/c/23: `#embed`, `__VA_OPT__`, `[[nodiscard]]`, `static_assert` message optional.
Checked by running the local compilers (GCC 14.2, Clang 19.1): `__STDC_VERSION__` values, `-std=c17` warnings for `__VA_OPT__`, `#warning`, `#elifdef`.
Listed, not fetched:
- https://en.cppreference.com/w/c/preprocessor
- https://en.cppreference.com/w/c/preprocessor/replace
- https://en.cppreference.com/w/c/preprocessor/conditional
- https://en.cppreference.com/w/c/language/constexpr
- https://gcc.gnu.org/onlinedocs/cpp/Pragmas.html
- https://gcc.gnu.org/onlinedocs/gcc/Common-Function-Attributes.html (the `format` attribute)
- https://www.open-std.org/jtc1/sc22/wg14/www/docs/n3220.pdf
My own design: the logger API and output format, the macro set, the tests.

Content without a source is the author's own design.
