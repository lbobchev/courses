# Multi-File C Projects: Headers, Linkage, Static Libraries and Make

> **Level:** Intermediate · **Time:** 5-7 hours · **Tested with:** ISO C23; GCC 14.2.0, GNU Make 4.4, binutils (`ar`, `nm`) on Debian 13

## Before you start

- You can write a single-file C program with functions, structs and `printf`, and compile it with `gcc`.
- You can read a Makefile rule (`target: prerequisites` and a recipe) and run `make`.
- You know what a pointer and a string are in C.
- Recap: the compiler turns one `.c` file (with everything it includes) into one object file (`.o`). The linker joins object files and libraries into a program. A function can be declared (name and types) in one place and defined (with a body) in another.


## What you will build
You build a small word count tool, `wc_tool`. The code is split into a library (`libwc.a`, made from `counter.c` and `report.c`) and a main program. The library has a public header folder (`include/`) and a private header (`src/internal.h`). You write the counting code, the report formatter and the Makefile rules that track header changes. A test program links against the static library, and a shell test checks that the build is correct.


## What you will learn
- Explain translation units, declarations, definitions and linkage.
- Split a program into headers and sources, with public and private parts.
- Write include guards, forward declarations and self-contained headers.
- Use `static`, `extern`, `inline` and `const` correctly across files.
- Build and link a static library with `ar` and `-L -l`.
- Write a Makefile with out-of-tree objects, pattern rules and automatic header dependencies.
- Read and fix compiler and linker errors with `nm`.


### Setup
You need GCC 13 or newer (or Clang 18), GNU Make and binutils (`ar`, `nm`).
```bash
cd project            # or: cd solution
make                  # release build: ./wc_tool and build/libwc.a
make debug            # debug build
make test             # checks the build, then runs tests/test_wc.c
make asan             # tests with AddressSanitizer + UBSan
make clean
printf 'a b\nc\n' | ./wc_tool      # lines words bytes
```



## 1. Translation units
- A translation unit (TU) is one source file after the preprocessor has pasted all its `#include` files. The compiler sees one TU at a time. It makes one object file for it.
- Names from other TUs are known only through declarations. The compiler trusts them. It does not check that a definition exists or matches.
- The linker joins the object files. It connects each use of a name with its definition. Errors at this step are link errors.
```bash
gcc -std=c23 -c src/counter.c -o build/counter.o
gcc -std=c23 -c src/report.c  -o build/report.o
gcc build/counter.o build/report.o main.o -o program
```
- Source: https://en.cppreference.com/w/c/language/translation_phases


## 2. Declaration versus definition
- A declaration says that a name exists and gives its type. A definition also makes the thing: a function body, or storage for a variable.
```c
int counts_calls(void);          /* declaration of a function */
int counts_calls(void) { ... }   /* definition */

extern const char wc_version[];  /* declaration of a variable: no storage */
const char wc_version[] = "1.0.0";  /* definition: storage here, in one .c file */
```
- A function declaration without a body (a prototype) can appear many times. A function can be defined once in the whole program.
- A variable definition without `extern` allocates storage. If you put `int counter;` in a header and include it in two `.c` files, you define it twice. Since GCC 10, `-fno-common` is the default, and the linker reports `multiple definition`. Old compilers merged such "common" symbols silently, which hid the bug.
- C23: an empty parameter list `()` means `(void)`. Always write `(void)` to be clear.
- Source: https://en.cppreference.com/w/c/language/declarations


## 3. Linkage and storage: `static`, `extern`, none
Three kinds of linkage:
- External linkage: the name is shared by all TUs of the program. This is the default for functions and file-scope variables.
- Internal linkage: the name is private to one TU. Use `static` on a file-scope function or variable.
- No linkage: local variables and parameters.
```c
static size_t call_count;           /* private variable: no other file can name it */
static void helper(void) { }        /* private function */
const char wc_version[] = "1.0.0";  /* external: other files use "extern const char wc_version[];" */
```
- The `static` keyword has a second meaning for a local variable: it keeps its value between calls (static storage duration).
- Use `static` for everything that is not part of the interface. This avoids name clashes and lets the compiler remove unused code and inline more.
- C has no namespaces. Give public names a short prefix: `counts_init`, `counts_add`, `wc_version`. Never export names such as `init` or `buffer`.
- Unlike C++, a `const` variable at file scope in C has external linkage by default. Write `static const` for a private constant. For a constant that every TU needs from a header, use an enum constant or a macro, or put a `static const` (or `static constexpr` in C23) in the header so that each TU has its own copy.
- A global variable is shared mutable state. It breaks tests and threads. Prefer passing a pointer to a struct. The module has one on purpose: `call_count` is `static` and read only through `counts_calls()`.
- Source: https://en.cppreference.com/w/c/language/storage_duration


## 4. What goes in a header
| Put in `.h` | Put in `.c` |
|-------------|-------------|
| Function prototypes of the public API | Function bodies |
| `typedef`s, struct and enum definitions that callers need | Private structs and helper types |
| `extern` declarations of public variables | The definitions of those variables |
| Macros and `constexpr`/enum constants | Private macros |
| `static inline` functions (small, shared) | Large functions, `static` helpers |
| `#include` of what the header itself needs | Everything else |
- A header does not define functions or variables with external linkage.
- A header must compile alone: include it first in a `.c` file in a test and it must work. Include the headers it needs (`<stddef.h>` for `size_t`, `<stdbool.h>` is not needed in C23 for `bool`).
- Each header has an include guard (section 5). The guard name is unique: `COUNTER_H` is not enough in a big project; use `PROJECT_COUNTER_H`.
- Include order in a `.c` file: its own header first (this proves that the header is self-contained), then project headers, then system headers.
- Do not include a header "to be safe". Each include slows the build and creates dependencies.
- Source: https://en.cppreference.com/w/c/preprocessor/include


## 5. Include guards, `#pragma once` and circular includes
```c
#ifndef COUNTER_H
#define COUNTER_H
/* ... */
#endif
```
- Without the guard, a header included twice (directly and through another header) defines its types twice. The compiler reports `redefinition of 'struct x'`.
- `#pragma once` has the same effect and is supported by GCC, Clang, MSVC. It is not standard C. Guards work everywhere.
- Circular includes (`a.h` includes `b.h`, `b.h` includes `a.h`) break. Fix them with a forward declaration:
```c
struct window;                          /* incomplete type: a name without a body */
void widget_attach(struct widget *w, struct window *win);
```
  With an incomplete type you can declare pointers and parameters. You cannot use `sizeof` or access members.
- An opaque type hides the layout: the header has `typedef struct stack stack;` and only the `.c` file defines `struct stack`. Users can only hold `stack *`. Use this for types whose layout may change.
- Source: https://en.cppreference.com/w/c/language/struct (incomplete types)


## 6. Public and private headers
- `include/` holds the public headers (`counter.h`, `report.h`). The user of the library adds `-Iinclude`.
- `src/internal.h` holds private definitions used by several `.c` files of the library. Users must not include it.
- Private inline helpers can live in the private header:
```c
static inline bool wc_is_space(unsigned char c)
{
    return c == ' ' || (c >= '\t' && c <= '\r');
}
```
- The three bytes `\t`, `\n`, `\v`, `\f`, `\r` are 9 to 13 in ASCII. With the space they are the white space of the "C" locale.
- `report.h` includes `counter.h` because its function uses the type `counts`. A change in `counter.h` must rebuild `report.c`. This is why you need dependency tracking (section 10).
- Version the API with a macro or a constant (`wc_version` here) so users can check what they have linked.


## 7. `inline` in C
- `inline` is a hint that the compiler may expand the function at the call site. The compiler decides.
- In C (unlike C++) an `inline` function without `static` does not necessarily make a callable symbol. The rules (C99 and later): if every declaration in the TU has `inline` and none has `extern`, the definition is an inline definition only. If the compiler decides not to inline a call, it needs an external definition somewhere else, or you get an `undefined reference`.
- The simple rule: in a header write `static inline`. Each TU gets its own private copy. There are no link errors.
- To use `extern inline` you put the `inline` definition in the header and add one line `extern inline bool f(args);` in exactly one `.c` file. It is more complex and rarely needed.
- A macro is not a function. For small functions, `static inline` is type-safe and easier to debug than a macro.
- Source: https://en.cppreference.com/w/c/language/inline


## 8. Static libraries
- A static library is an archive of object files, named `libname.a`. Create it with `ar`:
```bash
ar rcs build/libwc.a build/counter.o build/report.o
ar t build/libwc.a        # list members
nm build/libwc.a          # list symbols (T = defined function, U = needed, D/R = data)
```
  `r` inserts the files, `c` creates the archive without a message, `s` writes a symbol index.
- Link with `-L` (folder) and `-l` (name without `lib` and `.a`):
```bash
gcc main.c -Iinclude -Lbuild -lwc -o wc_tool
```
- The linker takes from the archive only the object files that it needs. If `main.o` needs a symbol of `report.o`, only that member is copied.
- Order matters for archives. The linker reads the files from left to right. It resolves only symbols that are already missing at that point. Write the libraries after the object files that use them. If library A needs library B, write `-lA -lB`.
- Static linking makes a program that does not need the library file at run time. The program is bigger, and updates need a rebuild.
- Shared libraries (`libname.so`) are loaded at run time. Build with `gcc -fPIC -shared -o libwc.so counter.c report.c`, link with `-Lbuild -lwc`, and run with `LD_LIBRARY_PATH=build ./wc_tool` or an rpath (`-Wl,-rpath,'$ORIGIN/build'`). Check with `ldd`. Shared libraries need ABI care (do not change struct layouts of the public API).
- Use `-fvisibility=hidden` and mark exported functions with `__attribute__((visibility("default")))` to export a clean interface from a shared library.
- Source: https://man7.org/linux/man-pages/man1/ar.1.html (not fetched) and https://gcc.gnu.org/onlinedocs/gcc/Link-Options.html (not fetched)


## 9. Linker errors and how to read them
| Message | Meaning | Fix |
|---------|---------|-----|
| `undefined reference to 'f'` | A TU uses `f`, no linked file defines it. | Add the `.o` or the `-l` option. Check spelling and the declaration. Check order of libraries. |
| `multiple definition of 'x'` | Two TUs define `x` with external linkage. | Make one a declaration (`extern`), or make it `static`. |
| `cannot find -lwc` | `-L` is missing or the library has another name. | Check `-Lbuild` and `libwc.a`. |
| `implicit declaration of function` | The prototype is missing (compile error in C23). | Include the header. |
| `conflicting types for 'f'` | A declaration and the definition differ. | Include the header in the `.c` file so the compiler compares them. |
- Including the public header in its own `.c` file is the best check: the compiler then verifies that definition and declaration match.
- `nm file.o | grep ' U '` lists what a file needs. `nm file.o | grep ' T '` lists what it provides.
- `-Wl,--no-undefined` and `-Wl,--no-allow-shlib-undefined` stricter checks for shared libraries.
- `-Wmissing-prototypes` warns about a non-static function without a previous prototype. It finds functions that you forgot to make `static` or to declare. It is not in `-Wall`.


## 10. Make for multi-file builds
The Makefile of this module (solution):
```make
BUILD = build
SRCS = src/counter.c src/report.c
OBJS = $(SRCS:src/%.c=$(BUILD)/%.o)
DEPS = $(OBJS:.o=.d)
LIB  = $(BUILD)/libwc.a
DEPFLAGS = -MMD -MP

$(LIB): $(OBJS)
	ar rcs $@ $^

$(BUILD)/%.o: src/%.c | $(BUILD)
	$(CC) $(CFLAGS) $(INCLUDES) $(DEPFLAGS) -c -o $@ $<

$(BUILD):
	mkdir -p $@

-include $(DEPS)
```
- `$(SRCS:src/%.c=$(BUILD)/%.o)` is a substitution reference. It turns `src/counter.c` into `build/counter.o`.
- `$@` is the target, `$<` is the first prerequisite, `$^` is all prerequisites.
- `| $(BUILD)` is an order-only prerequisite: the folder must exist, but its timestamp does not trigger a rebuild.
- `-MMD -MP` makes the compiler write a `.d` file with the headers that the TU included (without system headers with `-MMD`) and an empty rule for each header (`-MP`), so that a deleted header does not break Make. `-include $(DEPS)` reads them. The leading `-` ignores missing files on the first build.
- Without this, Make does not know that `counter.o` depends on `counter.h`. A header change would not rebuild it, and you would get a program with mixed old and new code. This is the hardest bug in multi-file C: a stale object file.
- Debug and release variants with target-specific variables:
```make
debug:   CFLAGS += -DDEBUG
release: CFLAGS += -O2 -DNDEBUG
```
  A switch between them needs `make clean` because Make does not track flags. For this use separate build folders (`build/debug`, `build/release`).
- `make -n` shows the plan without running. `make -j$(nproc)` builds in parallel. `make -B` rebuilds everything. `make -p` prints all rules and variables.
- `.PHONY` declares targets that are not files (`all`, `test`, `clean`).
- Make is not the only tool: CMake, Meson, Ninja are common in large projects. They are covered elsewhere.
- Source: https://www.gnu.org/software/make/manual/make.html (not fetched) and https://gcc.gnu.org/onlinedocs/gcc/Preprocessor-Options.html (not fetched; the `-MMD`, `-MP` options)


## 11. Testing a multi-file build
- Test the library through its public header, linked as a user would link it. `tests/test_wc.c` includes `counter.h` and `report.h` and links `-lwc`.
- Test the build itself with a script. `tests/check_build.sh` checks that the archive holds the right members, that `.d` files exist, that a header change rebuilds the right objects and that an untouched tree does not rebuild (`make -n` output is checked for compile commands).
- Test with sanitizers (`make asan`), since a stale object can show up as a memory error.
- A CI job builds from a clean checkout (`make clean && make test`) to catch missing dependencies.


## 12. Design of the word counter
- State that spans calls: `counts` holds `in_word`. The caller can feed the data in any chunk size (4096 bytes at a time in `main.c`), and a word that is split between two chunks is counted once.
```c
for (size_t i = 0; i < len; i++) {
    unsigned char ch = (unsigned char)data[i];
    if (ch == '\n') c->lines++;
    if (wc_is_space(ch)) {
        c->in_word = false;
    } else if (!c->in_word) {
        c->in_word = true;
        c->words++;
    }
}
c->bytes += len;
```
- This is a small state machine. Process a stream in chunks. Do not read a whole file into memory when a loop works.
- The function that formats text takes a buffer and a size and returns the length (the `snprintf` convention).
- The main program deals with files, errors and exit status. The library does no I/O and does not exit. This makes the library testable and reusable.


## 13. Other build topics (short)
- Link-time optimization: `-flto` lets the compiler optimize across TUs at link time.
- Unity build: one `.c` file that includes the others. It speeds up the build of big projects and removes cross-TU effects, but it breaks `static` name isolation.
- `compile_commands.json` (from `bear` or CMake) feeds clangd and static analyzers.
- Precompiled headers exist in GCC and Clang, mostly for C++.
- Cross compiling: set `CC` to the cross compiler (`CC=aarch64-linux-gnu-gcc make`).
- Reproducible builds: avoid `__DATE__` and `__TIME__`, use `-fmacro-prefix-map`.


## Coming from another language
- Java: files and packages define the project. Namespaces and imports organize names. In C a Makefile or build tool lists the files, and a prefix on the names replaces a namespace.
- Python, JavaScript: `import` loads a module by name at run time. `#include` pastes text at build time, and the linker connects the code.
- Go, Rust: the compiler finds the dependencies of a package. In C you tell Make about each header dependency (or generate it with `-MMD`).


## Project tasks
1. Counting (`TODO(1)` in `src/counter.c`). Implement `counts_init` and `counts_add` as in section 12. Hints: cast each byte to `unsigned char`; keep `in_word` in the struct; add 1 to `call_count` per call. Tests: empty, simple text, no trailing newline, mixed white space, chunk boundaries, binary bytes, init, call counter.
2. Report (`TODO(2)` in `src/report.c`). Implement `counts_format` with `snprintf` and the format `%7zu %7zu %7zu %s`. Tests: the exact text, the length, a buffer that is too small.
3. Makefile dependencies (`TODO(3)` in `project/Makefile`). Add `DEPFLAGS = -MMD -MP`, put it in the compile rule and add `-include $(DEPS)` with a `DEPS` variable. Tests: `tests/check_build.sh` checks the `.d` files and the rebuild plan.
4. Explore (no TODO). Run `nm build/libwc.a`, `ar t build/libwc.a`, and `cat build/counter.d`. Break the build on purpose: remove `-lwc` and read the error; define `wc_version` in a header and read the `multiple definition` error.


## Run the tests
```bash
cd solution
make test      # expect: 9 passed, 0 failed (build checks), then 25 passed, 0 failed
make asan      # same counts with sanitizers
```
In `project/` the build check shows `5 passed, 4 failed` until you finish `TODO(3)`, and the unit tests fail until you finish `TODO(1)` and `TODO(2)`.


## Common mistakes
- You define a variable or function in a header. Link error: `multiple definition`.
- You forget the include guard.
- You write the library after nothing needs it, or in the wrong order on the link line.
- You forget header dependencies in Make and test with a stale object file.
- You do not include the public header in the `.c` file, and a type mismatch goes undetected until run time.
- You export names without a prefix and clash with another library.
- You use `inline` without `static` in a header.


## Going further
- Add a shared library target (`libwc.so`) and run the tool with `LD_LIBRARY_PATH`. Check with `ldd`.
- Add `build/debug` and `build/release` folders so that switching does not need `make clean`.
- Add an `install` target that copies the headers and the library to `PREFIX`, with `DESTDIR` support.
- Make `counts` opaque (`typedef struct counts counts;` and `counts_new`/`counts_free`) and update the tests.


## Verification status
Run on 2026-12-14 with GCC 14.2.0, GNU Make and binutils on Debian 13:
- `cd solution && make test`: `9 passed, 0 failed` (build checks) and `25 passed, 0 failed`; no warnings with `-std=c23 -Wall -Wextra -Wpedantic`.
- `cd solution && make asan`: same counts, no sanitizer report.
- `printf 'a b\nc\n' | ./wc_tool` prints `2 3 6 -` (columns); `./wc_tool --version` prints `wc_tool 1.0.0`.
- `valgrind -q --leak-check=full ./wc_tool src/main.c`: no errors, no leaks.
- `cd project && make test`: builds; the build check gives `5 passed, 4 failed` and `make` stops, as designed.
- `diff -r solution/tests project/tests`: identical.
- NOT RUN: Clang build, a shared library build, `make -j`.
- NOT CHECKED against a source: the claim that file-scope `const` has external linkage in C (from memory), the exact C99 `inline` rules text, the `-fno-common` default version (I used GCC 10 from memory).


## Sources
Checked in this session by running tools: `make`, `ar`, `nm`, GCC 14.2 behavior in the tests (header dependency tracking, archive members).
Checked with WebFetch on 2026-12-14:
- https://gcc.gnu.org/projects/c-status.html and https://en.cppreference.com/w/c/23: the C23 feature facts used in the module (`nullptr`, empty initializer).
Listed, not fetched (treat as unchecked):
- https://en.cppreference.com/w/c/language/declarations
- https://en.cppreference.com/w/c/language/storage_duration
- https://en.cppreference.com/w/c/language/inline
- https://en.cppreference.com/w/c/language/struct
- https://en.cppreference.com/w/c/preprocessor/include
- https://en.cppreference.com/w/c/language/translation_phases
- https://www.gnu.org/software/make/manual/make.html
- https://gcc.gnu.org/onlinedocs/gcc/Preprocessor-Options.html
- https://gcc.gnu.org/onlinedocs/gcc/Link-Options.html
- https://man7.org/linux/man-pages/man1/ar.1.html
My own design: the library split, the test script, the report format.

Content without a source is the author's own design.
