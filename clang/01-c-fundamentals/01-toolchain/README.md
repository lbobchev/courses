# Toolchain, Build Pipeline and Debugging in Modern C

> **Level:** Beginner · **Time:** 5-7 hours · **Tested with:** ISO C23 (ISO/IEC 9899:2024); GCC 14.2.0 and Clang 19.1.7 (`-std=c23`); GDB; GNU Make

## Before you start

- You can write and run a small program in any language.
- You can use a Unix shell: `cd`, `ls`, run a program, read its exit code with `echo $?`.
- You can edit a text file in an editor of your choice.
- No C knowledge is needed. The theory sections below teach the C you need for this module.

## What you will build
You build a small command-line program, `hello`, that prints a greeting. It reads options (`-s` to shout, `-n COUNT` to repeat, `-h` for help, and an optional name). The module splits the code in three files (`hello.c`, `greet.c`, `greet.h`) so you can see the full build pipeline: preprocess, compile, assemble, link. You also drive the build with a Makefile and find a fault with the debugger (GDB).

## What you will learn
- Explain the four stages of the C build (preprocessor, compiler, assembler, linker) and name the file each stage makes.
- Run each stage alone with `-E`, `-S` and `-c`, and read the output.
- Choose compiler flags for warnings, standard version, optimization and debug data.
- Write a `main` function that reads `argc` and `argv` and returns a correct exit status.
- Use `printf` and `snprintf` format specifiers with the correct argument types.
- Set breakpoints, step, inspect variables and read a backtrace in GDB.
- Write a Makefile with a pattern rule, a test target and a clean target.

### Setup
You need a C compiler that supports C23 (GCC 13 or newer, or Clang 18 or newer), GNU Make and GDB. GCC 14 is the tested version. On Debian or Ubuntu:
```bash
sudo apt install build-essential gdb valgrind clang
gcc --version
make --version
gdb --version
```
Work from inside the module folder. The starter code is in `project/`. The finished code is in `solution/`.
```bash
cd project
make          # builds ./hello
make test     # builds and runs the tests (they fail until you finish the TODOs)
make asan     # rebuilds with AddressSanitizer and UBSan, then runs the tests
make clean    # removes build output
make preprocess assembly object   # run one build stage alone (see theory)
```
`make test` runs two checks: `test_greet` (C unit tests for `greet.c`) and `tests/run.sh` (shell tests that run `./hello`).



## 1. What C is, and which version this module uses
- C is a compiled language. A program called the compiler turns your source text into machine code before the program runs. There is no virtual machine and no garbage collector.
- ISO publishes the C standard. The versions are C89/C90, C99, C11, C17 and C23 (ISO/IEC 9899:2024, published in October 2024). C17 only fixed defects in C11. C23 is the newest.
- A free draft of C23 is document N3220 on the WG14 site. It is close to the final text.
- The flag `-std=c23` selects the C23 rules. Older GCC (before 14) and Clang (before 18) know it as `-std=c2x`.
- GCC 15 and newer use C23 with GNU extensions (`gnu23`) when you give no `-std` flag. Older compilers default to `gnu17`. Always write `-std=c23` in your Makefile so the build does not depend on the default.
- The `gnu` modes (`-std=gnu23`) turn on GNU extensions. The strict modes (`-std=c23`) do not. Use the strict mode with `-Wpedantic` to find code that is not portable.
- C has no standard build tool and no standard package manager. You use the compiler, the linker and a build tool such as Make.
- Source: https://en.cppreference.com/w/c/23 (feature list), https://gcc.gnu.org/projects/c-status.html (GCC version of each C23 feature), https://www.open-std.org/jtc1/sc22/wg14/www/docs/n3220.pdf (C23 draft).


## 2. The four build stages
A command like `gcc hello.c -o hello` runs four programs in order. The command `gcc` is a "driver". It calls the other programs for you.

```
hello.c --[preprocessor]--> hello.i --[compiler]--> hello.s --[assembler]--> hello.o --[linker]--> hello
```

1. Preprocessor: handles lines that start with `#`. It pastes header files, expands macros and removes comments. The output is still C text.
2. Compiler: checks the C rules and translates C to assembly language for the target CPU. This is where most of your errors and warnings come from.
3. Assembler: translates assembly text to machine code in an object file (`.o`). The object file is not runnable. It has holes where it needs addresses from other files.
4. Linker: joins object files and libraries. It fills the holes (it "resolves symbols") and writes the executable.

Run one stage at a time:
```bash
gcc -std=c23 -E hello.c -o hello.i     # stop after the preprocessor
gcc -std=c23 -S hello.c -o hello.s     # stop after the compiler: assembly text
gcc -std=c23 -c hello.c -o hello.o     # stop after the assembler: object file
gcc hello.o greet.o -o hello           # link only
```
The Makefile has the targets `preprocess`, `assembly` and `object` for these commands.

Look at what each stage makes:
```bash
wc -l hello.i                 # a small program gives hundreds of lines: the headers are pasted in
tail -n 20 hello.i            # your own code is at the end
less hello.s                  # assembly: look for "main:" and "call"
file hello.o hello            # "ELF 64-bit LSB relocatable" and "ELF ... executable" (or "pie executable")
nm hello.o                    # symbol table: T = defined here, U = needed from another file
objdump -d hello.o            # machine code and its assembly text
```
- A symbol marked `U` in `nm` output is a name the file uses but does not define. The linker must find it.
- Use `gcc -save-temps -c hello.c` to keep `hello.i` and `hello.s` while you do a normal build.
- Use `gcc -v hello.c` (verbose) to see the exact commands the driver runs (`cc1`, `as`, `collect2`/`ld`).
- Source: https://gcc.gnu.org/onlinedocs/gcc/Overall-Options.html (the `-c`, `-S`, `-E`, `-o` options and the stages).


## 3. The eight translation phases (what the preprocessor does exactly)
The C standard defines eight phases. The first four belong to the preprocessor.
1. Map source characters to the source character set. Replace trigraphs. (Trigraphs were removed in C23.)
2. Join lines that end with a backslash. This is how a long macro spans many lines.
3. Split the text into preprocessing tokens. Replace each comment with one space.
4. Run directives (`#include`, `#define`, `#if`) and expand macros.
5. Convert escape sequences like `\n` in string and character literals.
6. Join neighboring string literals: `"Hello, " "world"` becomes `"Hello, world"`.
7. Compile the tokens (check syntax and meaning, make code).
8. Link: resolve references between files and make the program image.
- Phase 6 is why you can split a long message on many lines without a `+` operator.
- Because a backslash joins lines in phase 2, a stray backslash at the end of a `//` comment line joins the next line to the comment. A line that "disappears" can have this cause.
- Source: https://en.cppreference.com/w/c/language/translation_phases


## 4. The smallest C program
```c
#include <stdio.h>

int main(void)
{
    printf("Hello, C!\n");
    return 0;
}
```
- `#include <stdio.h>` pastes the header `stdio.h` here. The header declares `printf`. Without it the compiler does not know `printf`. C23 and C99 and newer make this an error (older C only guessed the type).
- `int main(void)` is the entry point that the C runtime calls after it sets up the process. The word `void` in the parentheses means "no parameters". In C23 `int main()` also means no parameters. In C17 and older, `()` means "unspecified parameters". Write `(void)` in every function that takes no arguments. It is correct in all versions.
- A function in C has no class. There are no namespaces. Every non-`static` function name is global to the whole program.
- A string literal such as `"Hello, C!\n"` is an array of `char` that ends with a zero byte (`'\0'`). `\n` is the newline character.
- `return 0;` gives the exit status to the operating system. `0` means success.

Two valid standard forms of `main`:
```c
int main(void)
int main(int argc, char *argv[])
```
An implementation can offer more forms (for example a third `envp` parameter on Unix). Do not rely on them.
- In `main` only, the compiler adds `return 0;` if you reach the closing brace. Do not rely on it in other functions. Write `return` in `main` anyway so the code is clear.
- The header `<stdlib.h>` defines `EXIT_SUCCESS` (0) and `EXIT_FAILURE` (1, in practice). Use them when the meaning matters more than the number.
- On Unix only the low 8 bits of the status reach the shell. The shell shows them in `$?`. By convention `0` is success, `1` is a general error, `2` is wrong use of the command line, `126` and `127` mean "not executable" and "not found" (they come from the shell).
- Source: https://en.cppreference.com/w/c/language/main_function


## 5. argc and argv
```c
int main(int argc, char *argv[])
{
    for (int i = 0; i < argc; i++) {
        printf("argv[%d] = %s\n", i, argv[i]);
    }
    return 0;
}
```
- `argc` is the number of command-line words, including the program name. It is never negative.
- `argv` is an array of `argc + 1` pointers to strings. The standard guarantees `argv[argc] == nullptr`.
- `argv[0]` is usually the program name or path. It can be an empty string. Do not trust it for security decisions.
- The strings can be changed by your program, but their number and the array are fixed. Treat them as read-only unless you copy them.
- `char *argv[]` and `char **argv` mean the same thing in a parameter list.
- The shell, not your program, expands `*` and quotes. `./hello "Ada Lovelace"` gives one argument. `./hello Ada Lovelace` gives two.
- Source: https://en.cppreference.com/w/c/language/main_function


## 6. Headers, declarations and include guards
- A declaration tells the compiler a name and its type. A definition also makes the thing. Put declarations in a header (`greet.h`) and definitions in a `.c` file (`greet.c`).
- The compiler reads one `.c` file and everything it includes. This unit is a "translation unit". The compiler does not see your other `.c` files.
- `#include <name.h>` searches the system include paths. `#include "name.h"` searches the folder of the current file first, then the same paths as `<>`.
- Add `-Idir` to add a folder to the search paths.
- An include guard stops a header from being pasted twice in one translation unit:
```c
#ifndef GREET_H
#define GREET_H
/* declarations */
#endif
```
- `#pragma once` has the same goal. It is not in the standard, but GCC, Clang and MSVC support it. This module uses guards because they are standard.
- A header holds declarations, types, macros and `static inline` functions. It must not define normal functions or global variables. If two `.c` files include such a header, the linker reports "multiple definition".
- A header should include what it needs to be read alone. `greet.h` includes `<stddef.h>` for `size_t` and `<stdbool.h>` for older compilers.
- C23 adds `__has_include`. It tests if a header exists:
```c
#if __has_include(<stdbit.h>)
#include <stdbit.h>
#endif
```
- C23 adds `#elifdef` and `#elifndef` as short forms of `#elif defined(X)`.
- Source: https://en.cppreference.com/w/c/preprocessor/include and https://en.cppreference.com/w/c/preprocessor/conditional


## 7. Basic types, literals and C23 keywords
- Integer types: `char`, `short`, `int`, `long`, `long long`, each with `signed` and `unsigned` forms. Their sizes depend on the platform. `char` is exactly 1 byte. `CHAR_BIT` (in `<limits.h>`) is the bits per byte, 8 on every modern desktop and server system.
- Use `<stdint.h>` when you need an exact size: `int32_t`, `uint8_t`, `uint64_t`, and so on. Use `size_t` for sizes and array indexes. `size_t` is unsigned.
- `bool`, `true` and `false` are keywords in C23. You do not need `<stdbool.h>` any more (it still exists and works).
- `nullptr` is the null pointer constant of C23. Use it instead of `NULL` or `0`. Its type is `nullptr_t` (in `<stddef.h>`).
- `constexpr` in C23 declares an object whose value is known at compile time. You can use it where C needs a constant, for example an array size:
```c
constexpr int MAX_REPEAT = 100;
int counters[MAX_REPEAT];
```
  This is different from `const`. In C, a `const int` is not an integer constant expression. A macro `#define` has no type. A `constexpr` object has a type and a scope.
- `auto` in C23 lets the compiler find the type of an object from its initializer: `auto total = 10L;`. Use it only where the type is clear from the right side.
- `typeof(expr)` gives the type of an expression. C23 made it standard.
- `static_assert(cond);` checks a condition at compile time. The message is optional in C23. `static_assert` is now a keyword, so you do not need `<assert.h>`.
- Literals: decimal `1000`, hex `0xFF`, octal `017`, binary `0b1010` (C23), and digit separators `1'000'000` (C23). Suffixes: `u`, `l`, `ll`, `f`. A leading `0` makes a number octal: `010` is 8.
- An empty initializer `{}` is valid in C23 and sets everything to zero: `options opt = {};`
- Designated initializers set fields by name. Fields that you leave out become zero:
```c
options opt = {.name = nullptr, .shout = false, .help = false, .repeat = 1};
```
  The code in `greet.c` assigns a compound literal: `*out = (options){.repeat = 1};`
- Source: https://en.cppreference.com/w/c/language/constexpr, https://en.cppreference.com/w/c/language/nullptr, https://en.cppreference.com/w/c/language/auto, https://en.cppreference.com/w/c/language/integer_constant


## 8. The attribute syntax `[[...]]` (C23)
C23 adds standard attributes. They give the compiler or reader extra facts.
```c
[[nodiscard]] args_status parse_args(int argc, char *argv[], options *out);
[[maybe_unused]] static int debug_counter;
[[noreturn]] void fatal(const char *message);
[[deprecated("use parse_args")]] int old_parse(int argc, char *argv[]);
[[fallthrough]];
```
- `[[nodiscard]]` makes the compiler warn when the caller ignores the return value. Put it on a function that returns an error code. A caller that must ignore the result can write `(void)f();`.
- `[[maybe_unused]]` stops a warning for an unused name.
- `[[noreturn]]` marks a function that never returns (it calls `exit`, for example). C23 prefers this to the old `_Noreturn` keyword.
- `[[fallthrough]];` marks a deliberate fall through from one `case` to the next.
- `[[deprecated]]` makes the compiler warn at each use.
- `unreachable();` (in `<stddef.h>`, C23) tells the compiler that this point cannot be reached. If it is reached, the behavior is undefined. Use it only when you can prove it. The code in `greet.c` uses it after a `switch` that covers every enum value.
- Source: https://en.cppreference.com/w/c/language/attributes and https://en.cppreference.com/w/c/program/unreachable


## 9. printf and snprintf
```c
printf("Hello, %s! You are %d years old.\n", name, age);
```
- The first argument is the format string. Each `%` conversion takes the next argument. The types must match. If they do not match, the behavior is undefined, and the program can crash or print garbage.
- Common conversions:

| Format | Type of the argument |
|--------|----------------------|
| `%d` or `%i` | `int` |
| `%u` | `unsigned int` |
| `%ld`, `%lu` | `long`, `unsigned long` |
| `%lld`, `%llu` | `long long`, `unsigned long long` |
| `%zu`, `%zd` | `size_t`, `ssize_t` or `ptrdiff_t`-like signed size |
| `%x`, `%X`, `%o` | `unsigned int` in hex or octal |
| `%c` | `int` (one character) |
| `%s` | `const char *` (a string that ends with a zero byte) |
| `%p` | `void *` (cast other pointers: `(void *)p`) |
| `%f`, `%e`, `%g` | `double` (a `float` is promoted to `double`) |
| `%%` | a literal percent sign |

- Flags, width and precision: `%08lx` prints a `long` as hex, filled with zeros to 8 digits. `%-10s` left-aligns in 10 columns. `%.3f` prints 3 digits after the point. `%.*s` takes the precision from an `int` argument. `%5.2s` prints at most 2 characters in a field of 5.
- For fixed-width types use the macros of `<inttypes.h>`: `printf("%" PRIu64 "\n", value);` and `PRId32`, `PRIx8`, and so on.
- `printf` returns the number of characters written, or a negative number on error.
- Never pass user text as the format string: `printf(user_text)` lets the user write `%n` and `%s`. Write `printf("%s", user_text)` or `puts(user_text)`.
- `puts(s)` writes the string and a newline. `fputs(s, stdout)` writes no newline.
- `snprintf(buf, size, fmt, ...)` writes at most `size - 1` characters and always ends the string with a zero byte (if `size > 0`). It returns the length the complete text would have. If the result is `>= size`, the text was cut. `format_greeting` in this module returns this value so the caller can test it:
```c
char line[128];
int n = snprintf(line, sizeof line, "Hello, %s!", name);
if (n < 0 || (size_t)n >= sizeof line) {
    /* error or truncated */
}
```
- Do not use `sprintf` (no size limit) or `gets` (removed from the standard in C11).
- `stdout` is line buffered when it is a terminal and fully buffered when it is a pipe or file. Text can stay in the buffer when the program crashes. `fflush(stdout)` forces it out. `stderr` is not buffered. Write errors and usage text to `stderr`.
- Source: https://en.cppreference.com/w/c/io/fprintf and https://en.cppreference.com/w/c/types/integer (the `PRI` macros)


## 10. Strings in the first program
- A C string is an array of `char` that ends with `'\0'`. `strlen` counts the characters before it. The array needs one more byte than `strlen`.
- `strcmp(a, b) == 0` tests for equal strings. `a == b` compares addresses, not text.
- `strtol(text, &end, 10)` converts text to a `long`. After the call, `end` points to the first character it could not use. Check three things: `errno` (set it to 0 before), `end != text`, and `*end == '\0'`. `parse_args` does this check. `atoi` gives no error information, so avoid it.
- `toupper` takes an `int` that holds an `unsigned char` value (or `EOF`). Cast a `char` to `unsigned char` first, or a negative `char` gives undefined behavior.
```c
errno = 0;
char *end = nullptr;
long value = strtol(text, &end, 10);
if (errno != 0 || end == text || *end != '\0') {
    /* not a clean number */
}
```
- Source: https://en.cppreference.com/w/c/string/byte/strtol and https://en.cppreference.com/w/c/string/byte/toupper


## 11. Compiler flags that matter
| Flag | Meaning |
|------|---------|
| `-std=c23` | Use the C23 language rules. |
| `-Wall` | Turn on a large set of common warnings (it is not "all"). |
| `-Wextra` | Turn on more warnings, for example unused parameters and sign comparisons. |
| `-Wpedantic` | Warn about code that the standard does not allow. |
| `-Werror` | Make every warning an error. Use it in CI. Do not use it in a library that others build with other compilers. |
| `-pedantic-errors` | Make the pedantic warnings errors. |
| `-g` | Add debug data (names, lines). `-g3` adds macro definitions. |
| `-O0` | No optimization. Best for debugging. This is the default. |
| `-O1`, `-O2`, `-O3` | More optimization. `-O2` is the usual release level. |
| `-Og` | Optimize but keep the code debuggable. |
| `-Os` | Optimize for code size. |
| `-c` | Compile to an object file, do not link. |
| `-o file` | Name the output file. |
| `-Idir` | Add a header search folder. |
| `-Ldir -lname` | Add a library search folder. Link `libname.so` or `libname.a`. |
| `-DNAME`, `-DNAME=value`, `-UNAME` | Define or remove a macro. |
| `-MMD -MP` | Write a `.d` file with the header dependencies (used with Make). |
| `-fsanitize=address,undefined` | Add runtime checks. |
| `-fanalyzer` | GCC static analyzer. Slow. Works best on C. |
| `-pthread` | Compile and link for POSIX threads. |
| `-static` | Link libraries into the executable. |
| `-v` | Show the commands the driver runs. |
| `-save-temps` | Keep the `.i`, `.s` and `.o` files. |
| `-fno-omit-frame-pointer` | Keep frame pointers. Gives better sanitizer and profiler stacks. |

- Warnings are your best free tool. Read each one. Fix the cause. Do not hide a warning with a cast.
- Order matters for libraries: put `-lname` after the files that use it. `gcc main.c -lm` works. `gcc -lm main.c` can fail with "undefined reference".
- Useful single warnings that `-Wall -Wextra` do not turn on: `-Wshadow` (a local hides another name), `-Wconversion` (a conversion can change a value), `-Wformat=2`, `-Wnull-dereference`, `-Wstrict-prototypes` (not needed in C23 because `()` means `(void)`), `-Wvla`.
- GCC and Clang accept almost the same flags. Clang has `-Weverything` (use it only to explore). GCC has no equivalent.
- Source: https://gcc.gnu.org/onlinedocs/gcc/Option-Summary.html, https://gcc.gnu.org/onlinedocs/gcc/Warning-Options.html, https://clang.llvm.org/docs/UsersManual.html


## 12. Feature test macros (POSIX and GNU APIs)
- With `-std=c23` the system headers show only the standard C names. A POSIX function such as `fileno`, `strdup` (in C23 `strdup` is standard), `sigaction` or `fork` can be hidden.
- Define a feature test macro in the source, before the first `#include`:
```c
#define _POSIX_C_SOURCE 200809L   /* POSIX.1-2008 */
#include <unistd.h>
```
- `_GNU_SOURCE` turns on everything that glibc offers. It is the simple choice when you need Linux-only calls.
- Put the define in the source file, not on the command line. If both define it, GCC warns "`_GNU_SOURCE` redefined" when the two values differ.
- Source: https://man7.org/linux/man-pages/man7/feature_test_macros.7.html


## 13. Linking, libraries and common linker errors
- Each `.c` file becomes one `.o` file. The linker joins them.
- `undefined reference to 'foo'`: you declared and called `foo` but no linked file defines it. Check that you passed the right `.o` or `-l` option.
- `multiple definition of 'foo'`: two linked files define `foo`. Often a function defined in a header, or a global variable defined (not just declared) in a header.
- A `static` function or variable has internal linkage. It is private to its file and does not clash. The linker does not see it.
- A static library (`libx.a`) is an archive of `.o` files made with `ar rcs libx.a a.o b.o`. The linker copies only the objects it needs into the executable.
- A shared library (`libx.so`) is loaded when the program starts. `ldd ./hello` lists the shared libraries a program needs. Every program here uses `libc.so`.
- Tools: `nm` (symbols), `objdump -d` (disassemble), `readelf -h` (ELF header), `size` (section sizes), `strings` (text in the file), `file`.
- Source: https://gcc.gnu.org/onlinedocs/gcc/Link-Options.html and https://man7.org/linux/man-pages/man1/ld.1.html


## 14. Make and a first Makefile
A Makefile has rules: `target: prerequisites` followed by recipe lines. Each recipe line starts with a TAB.
```make
CC = gcc
CFLAGS = -std=c23 -Wall -Wextra -Wpedantic -g

hello: hello.o greet.o
	$(CC) $(CFLAGS) -o $@ $^

%.o: %.c greet.h
	$(CC) $(CFLAGS) -c -o $@ $<

.PHONY: clean
clean:
	rm -f hello *.o
```
- `$@` is the target. `$<` is the first prerequisite. `$^` is all prerequisites.
- `%.o: %.c` is a pattern rule. It builds any `.o` from the `.c` with the same name.
- `.PHONY` marks targets that are not files, so Make runs them always.
- Make rebuilds a target only when a prerequisite is newer. List the headers a file includes, or Make does not rebuild when the header changes. The flags `-MMD -MP` generate this list for you.
- Run `make -n` to see the commands without running them. Run `make -j4` to run four jobs in parallel.
- The variable `CFLAGS` set on the command line (`make CFLAGS="..."`) replaces the value in the file. The `asan` target uses this to add sanitizer flags to compile and link steps.
- Source: https://www.gnu.org/software/make/manual/make.html


## 15. Debugging with GDB
Compile with `-g` and `-O0` so GDB has names and lines.
```bash
gcc -std=c23 -g -O0 hello.c greet.c -o hello
gdb ./hello
(gdb) break main
(gdb) run -s -n 2 Ada
```
`run` takes the program arguments. You can also use `gdb --args ./hello -s Ada`.

| Command | Short | What it does |
|---------|-------|--------------|
| `break main` | `b` | Stop at the start of `main`. Also `break greet.c:20` and `break format_greeting`. |
| `run [args]` | `r` | Start the program. |
| `next` | `n` | Run one line, do not enter calls. |
| `step` | `s` | Run one line, enter calls. |
| `finish` | | Run until the current function returns. Shows the return value. |
| `continue` | `c` | Run until the next stop. |
| `print expr` | `p` | Show a value. `p argc`, `p argv[1]`, `p *opt`, `p/x value`. |
| `print array@n` | | Show n elements: `p *argv@argc`. |
| `display expr` | | Show the expression at each stop. |
| `info locals` | | Show all local variables. |
| `info args` | | Show the function arguments. |
| `backtrace` | `bt` | Show the call stack. |
| `frame n`, `up`, `down` | | Move in the call stack. |
| `x/16xb ptr` | | Examine memory: 16 bytes in hex. `x/s str` shows a string. |
| `ptype expr` | | Show the type. |
| `watch var` | | Stop when `var` changes. |
| `tbreak`, `delete`, `disable` | | Temporary breakpoint, delete, disable. |
| `break f if x > 3` | | Conditional breakpoint. |
| `layout src` | | Text UI with source. `Ctrl-X A` leaves it. |
| `quit` | `q` | Leave GDB. |

- A crash (for example a segmentation fault, `SIGSEGV`) stops GDB at the faulting line. Type `bt` to see how you got there, then `info locals`.
- An optimized build (`-O2`) can show variables as `<optimized out>`. Use `-O0` or `-Og` to debug.
- `core` files: run `ulimit -c unlimited`, make the program crash, then `gdb ./hello core`. On many systems the core file goes to a system service (`coredumpctl gdb`).
- Source: https://sourceware.org/gdb/current/onlinedocs/gdb.html


## 16. Reading errors: a short guide
| Message | Cause |
|---------|-------|
| `implicit declaration of function 'x'` | You forgot a header, or a name is wrong. In C23 this is an error. |
| `unused parameter 'argc'` | A parameter is not used. Remove the name, use `[[maybe_unused]]`, or write `(void)argc;`. |
| `comparison of integer expressions of different signedness` | You compare `int` and `size_t`. Use one type for both. |
| `format '%d' expects argument of type 'int', but argument 2 has type 'long'` | The format and the argument do not match. |
| `control reaches end of non-void function` | A path in a function with a return type has no `return`. |
| `undefined reference to 'x'` | A linker error. See section 13. |
| `Segmentation fault` | The program used a bad address. Use GDB or AddressSanitizer. |


## Coming from another language
- Java: there is no runtime and no class. `main` is a plain function. Header files replace imports. `#include` pastes text. It does not load a namespace.
- Python, JavaScript: you must compile before you run. A type error is found at build time, but many memory errors are found only at run time (or never).
- Every language: the C standard library is small. It has no list, map, or thread-safe string type.


## Project tasks
1. `parse_args` in `greet.c` (`TODO(1)`). Goal: fill the `options` struct from the command line. Hints: assign the defaults first with a compound literal; use `strcmp` for the option names; use `strtol` with the three checks from section 10; return the error codes for a missing value, a bad number and an unknown option. How the tests check it: `test_greet` calls `parse_args` with many argument lists and tests the struct and the return code.
2. `format_greeting` in `greet.c` (`TODO(2)`). Goal: write `Hello, <name>!` into a buffer. Hints: use `snprintf`; the default name is `world`; when `shout` is set, change only the characters that `snprintf` wrote (stop at `'\0'`); return the value of `snprintf`. How the tests check it: `test_greet` checks the text, the returned length, and a buffer that is too small (the string must stay valid and the return value must be the full length).
3. `main` in `hello.c` (`TODO(3)`). Goal: connect the two functions to the command line. Hints: follow the four steps in the comment; use `stderr` for errors; return 2 for wrong usage. How the tests check it: `tests/run.sh` runs `./hello` with different arguments and compares the output and the exit status.
4. (No TODO, practice) Run each build stage alone with `make preprocess assembly object`. Open `hello.i` and `hello.s`. Run `nm hello.o`.
5. (No TODO, practice) Start `gdb --args ./hello -s -n 2 Ada`. Break in `format_greeting`, step through it, print `*opt` and `buf`, and use `finish` to see the return value.


## Run the tests
```bash
cd solution
make test
```
Expected output for `solution/`:
```
25 passed, 0 failed
7 passed, 0 failed
```
`make asan` gives the same result with AddressSanitizer and UBSan on. In `project/` the tests fail (`4 passed, 21 failed`, then an error from `make`) until you finish the TODOs.


## Common mistakes
- You forget `-std=c23` and use a compiler that defaults to an older mode. A C23 keyword such as `nullptr` then fails to compile.
- You write `printf(text)` with text from a user. Use `printf("%s", text)`.
- You compare strings with `==`. Use `strcmp`.
- You put a definition (not a declaration) in a header. The linker then reports `multiple definition`.
- You use `-lm` or another `-l` option before the source files. Put libraries last.
- You pass a `char` to `toupper` without a cast to `unsigned char`.
- You ignore a warning because the program "works".


## Going further
- Add the option `--name=VALUE` as a second way to give the name. Add tests first.
- Add `-MMD -MP` to the Makefile so Make tracks header changes. Add `-include $(wildcard *.d)`.
- Build with `clang` (`make CC=clang`) and compare the warnings with GCC.
- Use `objdump -d -M intel hello.o` and find the call to `puts`. Why does the compiler change `printf("x\n")` to `puts`? (Read the assembly. This is a normal optimization.)


## Verification status
Run on 2026-12-14 with GCC 14.2.0, Clang 19.1.7 and GNU Make on Debian (glibc 2.41):
- `cd solution && make test`: `25 passed, 0 failed` and `7 passed, 0 failed`. No compiler warnings.
- `cd solution && make asan`: both test programs pass with AddressSanitizer and UBSan.
- `cd project && make test`: builds without errors. Tests fail as designed (`4 passed, 21 failed`).
- `clang -std=c23 -Wall -Wextra -Wpedantic -c solution/greet.c`: no warnings.
- `diff -r solution/tests project/tests`: identical.
- NOT RUN: GCC 15 and Clang 20 (not installed). The code uses no feature newer than GCC 13 and Clang 18.
- `gdb -batch` with `break format_greeting`, `run`, `bt`, `p *opt`, `finish`: worked; the `finish` value was 11. `make preprocess assembly object` worked (`hello.i` has 630 lines; `nm hello.o` lists `T main` and `U parse_args`).
- NOT RUN: `-save-temps`, `-v`, `-fanalyzer` examples, core files, `layout src`. Their text comes from the documents under Sources.


## Sources
Checked with WebFetch on 2026-12-14:
- https://gcc.gnu.org/projects/c-status.html: GCC version of each C23 feature (`nullptr`, `constexpr`, `typeof`, `auto` from GCC 13; `unreachable` GCC 13; `stdckdint.h`, `_BitInt` GCC 14; `#embed` GCC 15; default `gnu23` since GCC 15).
- https://en.cppreference.com/w/c/23: C23 feature list (`nullptr`, `constexpr`, empty initializer, binary literals, digit separators, `static_assert` message optional, `bool` keyword).

Cited from the standard documentation, not fetched in this session (treat as unchecked by me):
- https://www.open-std.org/jtc1/sc22/wg14/www/docs/n3220.pdf: C23 draft (empty parameter list means `(void)`, trigraph removal, translation phases).
- https://en.cppreference.com/w/c/language/main_function: `main` forms, `argv[argc]` is null.
- https://en.cppreference.com/w/c/io/fprintf: format conversions, `snprintf` return value.
- https://en.cppreference.com/w/c/language/attributes: `nodiscard`, `maybe_unused`, `noreturn`, `fallthrough`, `deprecated`.
- https://en.cppreference.com/w/c/program/unreachable: `unreachable()`.
- https://en.cppreference.com/w/c/language/translation_phases: eight phases.
- https://en.cppreference.com/w/c/string/byte/strtol and https://en.cppreference.com/w/c/string/byte/toupper: `strtol` checks, `toupper` argument rule.
- https://gcc.gnu.org/onlinedocs/gcc/Overall-Options.html, https://gcc.gnu.org/onlinedocs/gcc/Option-Summary.html, https://gcc.gnu.org/onlinedocs/gcc/Warning-Options.html, https://gcc.gnu.org/onlinedocs/gcc/Link-Options.html: compiler flags.
- https://clang.llvm.org/docs/UsersManual.html: Clang options.
- https://man7.org/linux/man-pages/man7/feature_test_macros.7.html: feature test macros.
- https://www.gnu.org/software/make/manual/make.html: Make rules and automatic variables.
- https://sourceware.org/gdb/current/onlinedocs/gdb.html: GDB commands.
- https://man7.org/linux/man-pages/man1/ld.1.html: linker.
Not from a source (my own design): the program, the exit codes 1 and 2 for this tool, the test cases.

Content without a source is the author's own design.
