# API Design, Ownership, and Error Handling in C

> **Level:** Intermediate · **Time:** 5-6 hours · **Tested with:** ISO C23; gcc 14.2 and clang 19 (`-std=c23`); AddressSanitizer and UBSan

## What you will build

You build a small key-value store library. The library is named `kv`. The caller sees only an opaque handle. An opaque handle is a pointer to a type whose fields are hidden.

The library has these features:

- It copies keys and values.
- It reports errors with a status enum.
- It loads a text file with one `goto` cleanup path.
- It clones a store with the `cleanup` attribute.
- It supports a versioned statistics struct.

The tests run under AddressSanitizer (ASan). A leak or an invalid memory access makes the tests fail.

## What you will learn

- Design a header that exposes a stable interface and hides the data layout.
- State the ownership and lifetime rules for every pointer in an API.
- Choose between return codes, `errno`, out-parameters, and error structs.
- Write cleanup code with `goto` and with the `cleanup` attribute.
- Use `[[nodiscard]]`, `const`, and `restrict` to make misuse harder.
- Keep an API stable across versions (ABI and API compatibility).

## Before you start

Prerequisites (skills):

- You can write a function that returns an error code to its caller.
- You can allocate memory with `malloc` and release it with `free`.
- You know what a `struct`, a pointer to a `struct`, and a function pointer are.
- You can split a program into a `.h` file and a `.c` file.
- You can read a `Makefile` with the targets `all`, `test`, `asan`, and `clean`.

Setup:

1. Install the tools. You need `gcc` 14 or `clang` 18 or newer. You also need `make`.
2. Run these commands in the `solution` folder or the `project` folder.

```sh
cd solution          # or: cd project
make test            # AddressSanitizer + UBSan build, runs the 8 tests
make asan            # same tests with the plain build flags plus sanitizers
make clean
```

3. To use another compiler, run `make test CC=clang`.

## 1. What an API is, and what can break

The API (application programming interface) is what the caller can write. It consists of function names, types, and the rules in the header. The ABI (application binary interface) is what the compiled code agrees on. It consists of the sizes and layout of structs, the calling convention, and the symbol names. A change can keep the API and still break the ABI. An example is a new field in a public `struct`.

There are two kinds of compatibility:

- Source compatibility: old code still compiles.
- Binary compatibility: old compiled code still links and runs with a new library.

Design your code to keep both kinds when you can. The rest of this module shows how.

## 2. Header layout

A header declares the interface. It holds no definitions of functions or variables. The exceptions are `static inline` functions and constants.

```c
#ifndef KV_H
#define KV_H

#include <stddef.h>

typedef struct kv kv;                 /* opaque: no fields visible */

[[nodiscard]] int kv_open(kv **out);
void kv_close(kv *store);

#endif
```

Rules:

1. Use an include guard (`#ifndef`, `#define`, and `#endif`), or use `#pragma once`. `#pragma once` is not standard C, but all main compilers support it. Guard names must include the project name.
2. Include only what the header itself needs. For example, include `<stddef.h>` for `size_t`. Do not rely on the user to include something first. A header must compile alone. Test it with `cc -std=c23 -fsyntax-only -x c kv.h`.
3. Prefix all public names (`kv_` and `KV_`). C has one global name space for functions and macros.
4. Do not declare a function without a prototype. `int f();` means "unspecified parameters" before C23. Since C23, it means `int f(void)`. Write `(void)` anyway, for clarity and for older compilers.
5. Keep macros to a minimum. A macro has no scope and no type.
6. Put the version in the header (`KV_VERSION_MAJOR`) and in a function (`kv_version()`). A program can then check the version at compile time and at run time.

For C++ users, add `extern "C"` guards when C++ code uses your library:

```c
#ifdef __cplusplus
extern "C" {
#endif
/* declarations */
#ifdef __cplusplus
}
#endif
```

## 3. Opaque types

An opaque type is declared, but not defined, in the header:

```c
typedef struct kv kv;
```

The definition is in the `.c` file:

```c
struct kv {
    entry *items;
    size_t count;
    size_t capacity;
};
```

The benefits are these. The caller cannot read or write the fields. You can change the layout without breaking the ABI. The caller can hold only a pointer. So the library must allocate the object (`kv_open`) and free it (`kv_close`).

The cost is one heap allocation for each object. The caller cannot use stack objects. If you need stack objects, expose a struct with a `size` field and reserved space. Or expose an `init` function. Accept the ABI limits that come with this choice. Section 12 shows the usual patterns.

Do not use `typedef void *kv_handle;`. A `void *` lets the caller pass any pointer by mistake. A named incomplete struct type gives you type checking at no cost.

## 4. Ownership and lifetime conventions

Every pointer in an API has an owner. State the owner in the header, for each function. Use these fixed words:

| Word | Meaning |
|---|---|
| **owned** / **transfer** | The callee takes the pointer and must free it. The caller must not use it again. |
| **borrowed** | The callee uses the pointer during the call only. The caller keeps ownership. |
| **copy** | The callee makes its own copy. The caller can free or change the original at once. |
| **valid until** | A pointer that the library gives out stays valid until a named event. An example is the next change of the store. |

In the `kv` library:

- `kv_open(&s)`: the caller owns `s`, and the caller must call `kv_close(s)`.
- `kv_put(s, key, value, len)`: the library **copies** `key` and `value`.
- `kv_get(s, key, &value, &len)`: `value` is **borrowed from the store**. It is valid until the next `kv_put` or `kv_delete` on the same store, or until `kv_close`.
- `kv_close(NULL)` is allowed, like `free(NULL)`.

Naming conventions help. Use `_create` and `_destroy`, `_new` and `_free`, `_open` and `_close`, or `_init` and `_deinit`. Keep one pair for one type. A function that returns a new object, with a name like `kv_clone`, must say in its comment who frees the result.

Rules of thumb:

1. The code that allocates a thing must also provide the function that frees it. This matters on Windows, where the library and the program can use different heaps.
2. Do not return a pointer to a local (automatic) object.
3. Do not store a borrowed pointer past the call, unless the documentation says that the pointer is valid longer.
4. Give a function a caller-supplied buffer when the result is small and bounded (the `snprintf` style). Return an owned pointer when the size is unknown.
5. After `free(p)`, set your pointer to `NULL` if the pointer stays in scope. This turns a double free into a harmless `free(NULL)`.

## 5. const correctness

- `const T *p` means: through `p`, you cannot modify the object. Use it for every input pointer that the function does not change. An example is `kv_get(const kv *store, ...)`.
- `T *const p` means: `p` cannot point to another object. This is rarely useful in a parameter list.
- Use `const char *key` for text input. Then passing a string literal is legal.
- Do not cast `const` away to modify an object. Modifying an object that is defined `const` is UB.
- A getter that returns a pointer into an object returns `const T *`, unless the caller may modify the object.

C23 detail: the search functions in `<string.h>` (`strchr`, `strstr`, `memchr`, and others) are now generic over the const qualification of their first argument. A `const char *` argument gives a `const char *` result. Source: https://en.cppreference.com/w/c/string/byte/strchr

## 6. Error handling patterns

C has no exception mechanism. There are four common patterns.

**a) Return a status code. Put the results in out-parameters.** This pattern is used in this module:

```c
kv_status kv_get(const kv *store, const char *key, const void **value, size_t *len);
```

- Advantage: it is simple, explicit, and thread-safe. It has no global state.
- Disadvantage: the real result moves into out-parameters.
- Use an `enum` with a zero value for success. Add a `*_strerror(status)` function that returns a static string.

**b) Return the value. Signal failure with a special value** such as `NULL`, `-1`, or `SIZE_MAX`. For example, `malloc` returns `NULL`. Use this pattern when failure has one cause, or when the caller needs no detail.

**c) `errno`** (`<errno.h>`). The library sets a per-thread integer when a failure happens. The standard gives these rules:

- `errno` is a modifiable lvalue of type `int`. In practice, it is thread-local.
- A successful call can change `errno` to a non-zero value. So check `errno` only after the function reports a failure.
- Set `errno = 0` before a call only where the documentation says to. An example is `strtol` with the range check.
- Save `errno` before any call that can change it. An example is a cleanup call such as `fclose` in an error path.

Use `errno` when you wrap POSIX or C library calls, and you want to pass the cause on.

**d) An error struct or an error object.** The function fills a struct that has a code, a message, and possibly a position:

```c
typedef struct {
    int code;
    char message[128];
    size_t offset;
} parse_error;

bool parse(const char *text, result *out, parse_error *err);
```

Use this pattern for parsers, and for libraries where the caller needs a readable reason. The caller can pass `NULL` when it does not need the details.

Choose one style for the whole library. Do not mix the styles.

Rules for error paths:

1. A failing function leaves the output parameter unchanged, or it sets the parameter to a known value (`NULL`). Pick one rule, state it, and test it. `kv_load_file` sets `*out = NULL` on every failure.
2. A failing function leaves the object in a valid state (the strong guarantee), or the documentation states otherwise. `kv_put` gives the strong guarantee: on `KV_ERR_NOMEM`, the store is unchanged.
3. Validate arguments at the API border, and return `KV_ERR_INVALID`. Inside the library, use `assert` for conditions that only a library bug can break.
4. Do not call `exit` or `abort` from library code for a recoverable error, such as out of memory.
5. Do not ignore the error from `fclose`, `fflush`, or `fwrite` for files that you write.

## 7. `[[nodiscard]]`, `[[maybe_unused]]`, and `[[deprecated]]` (C23 attributes)

C23 standardizes the attribute syntax `[[...]]`, and these attributes. Source: https://en.cppreference.com/w/c/language/attributes

| Attribute | Use |
|---|---|
| `[[nodiscard]]` or `[[nodiscard("reason")]]` | Warn when the caller drops the return value. |
| `[[maybe_unused]]` | No warning for an unused entity. |
| `[[deprecated]]` or `[[deprecated("reason")]]` | Use is allowed, but discouraged. |
| `[[fallthrough]]` | A `case` fall-through is intended. |
| `[[noreturn]]` | The function does not return. (`_Noreturn` is deprecated.) |
| `[[unsequenced]]`, `[[reproducible]]` | Function purity hints for the optimizer. |

```c
[[nodiscard("check the status")]] kv_status kv_put(kv *store, const char *key,
                                                    const void *value, size_t len);

[[deprecated("use kv_put")]] int kv_set(kv *store, const char *key, const char *value);
```

Put `[[nodiscard]]` on every function whose result is an error status. Put it also on functions that return an owned pointer, because a dropped result is a leak. Support: gcc 11 and clang 9 (C23 mode). Source: https://gcc.gnu.org/projects/c-status.html

Compiler-specific attributes use a prefix, for example `[[gnu::cleanup(f)]]` or `[[gnu::format(printf, 1, 2)]]`. An unknown attribute is ignored, with a warning. In C before C23, use `__attribute__((...))` for GNU compilers.

## 8. Cleanup with `goto`

This is the classic pattern for a function that acquires several resources. The function has one exit label. The resources are freed in reverse order. The variables are set to "nothing" at the top of the function.

```c
kv_status kv_load_file(const char *path, kv **out)
{
    *out = nullptr;
    kv_status st = KV_OK;
    kv *store = nullptr;
    FILE *f = fopen(path, "r");
    if (f == nullptr) {
        return KV_ERR_IO;
    }
    st = kv_open(&store);
    if (st != KV_OK) {
        goto done;
    }
    char line[1024];
    while (fgets(line, sizeof line, f) != nullptr) {
        /* ... parse; on error: st = KV_ERR_PARSE; goto done; */
    }
done:
    fclose(f);
    if (st == KV_OK) {
        *out = store;
    } else {
        kv_close(store);
    }
    return st;
}
```

Rules:

- Jump forward only, to a label at the end of the function.
- Do not jump over the initialization of a variable that the cleanup code reads. Set all cleanup variables before the first `goto`.
- In C, you cannot `goto` into the scope of a variable-length array.
- The cleanup functions accept the "nothing" value. `free(NULL)` and `kv_close(NULL)` do nothing.
- One label per function is normal. If you need several labels (for example `err_close` and `err_free`), name each label after what it undoes.

## 9. Cleanup with `[[gnu::cleanup]]` (GNU extension)

GCC and clang run a function when a variable leaves its scope. The scope can end at the end of a block, at a `return`, at a `break`, or at a `goto` that leaves the scope. The function receives a pointer to the variable.

```c
static void kv_autoclose(kv **p)
{
    kv_close(*p);
}

kv_status kv_clone(const kv *src, kv **out)
{
    [[gnu::cleanup(kv_autoclose)]] kv *copy = nullptr;
    kv_status st = kv_open(&copy);
    if (st != KV_OK) {
        return st;
    }
    /* put every entry; on error: return st; the copy is freed */
    *out = copy;
    copy = nullptr;        /* ownership moved: the cleanup now frees nothing */
    return KV_OK;
}
```

Facts:

- This attribute is not ISO C. It works in gcc and clang. It does not work in MSVC. Use it only in code that targets those compilers. Keep a macro so that you can switch it off.
- The variable must be initialized, or the function must accept an indeterminate value. Initialize the variable with `nullptr`.
- The cleanup does not run when the program calls `exit`, `abort`, `longjmp`, or `_Exit`. It also does not run when a signal leaves the function. (From memory of the GCC manual. NOT re-checked in this module. Source: https://gcc.gnu.org/onlinedocs/gcc/Common-Variable-Attributes.html)
- The "transfer of ownership" idiom: set the variable to `nullptr` after you give the object away.

This attribute is a form of RAII (resource acquisition is initialization) in C. It is often easier to read than a `goto` chain. However, it hides the control flow. Choose one style for each code base.

## 10. `defer` (C2y, draft, not yet standard)

WG14 develops a technical specification (TS 25755) for a `defer` statement. A `defer` statement runs code when the enclosing block exits. At the time of this module, the WG14 project page lists the draft as N3928. The page says the work is still in development. A technical specification is not part of the C standard. The syntax and the rules can change. Source: https://www.open-std.org/jtc1/sc22/wg14/www/projects

Idea (draft, not final syntax):

```c
/* NOT valid C23. Draft idea from the defer TS. */
FILE *f = fopen(path, "r");
if (f == NULL) { return KV_ERR_IO; }
defer fclose(f);
```

Compiler status in the sources of this module: the GCC C status page does not list `defer`. The clang C status page does not list a `defer` TS entry. gcc and clang have experimental or vendor support in some versions. This module did NOT verify that support. Do not use `defer` in code that you ship, until you check the compiler documentation.

## 11. `restrict`

`restrict` is a promise from the programmer to the compiler. During the lifetime of the pointer, the object that the pointer points to is accessed only through this pointer, or through pointers derived from it. If the promise is false, the behavior is UB (6.7.4.2 in C17).

```c
void *memcpy(void *restrict dest, const void *restrict src, size_t n);
```

The standard library uses `restrict` where overlap is a mistake: `memcpy`, `strcpy`, and `snprintf`. `memmove` has no `restrict`, because `memmove` handles overlap.

Use `restrict` in your API on pointer parameters that never alias. An example is two out-parameters. It documents the rule, and it helps the optimizer in loops. Do not use `restrict` when you are unsure.

```c
kv_status kv_get(const kv *store, const char *key,
                 const void **restrict value, size_t *restrict len);
```

## 12. Extensible structs and ABI stability

These rules keep the ABI stable:

1. Never change the layout of a public `struct`. Opaque types avoid this problem.
2. Never reorder an enum, and never change an enum value or the meaning of a value. Add new values at the end. Tell callers to handle unknown values.
3. Never change the signature of an exported function. Add a new function (for example `kv_put2`), and keep the old function.
4. Never change the size or the meaning of a function-like macro that the compiled caller expands.
5. Export only the symbols that you mean to export. See the symbol visibility rule below.

**Versioned struct (size field).** For a struct that the caller allocates and the library fills, put a `struct_size` field first. The library fills only the bytes that the caller knows:

```c
typedef struct kv_stats {
    size_t struct_size;
    size_t count;
    size_t value_bytes;
    size_t capacity;       /* added in a later version */
} kv_stats;

kv_stats s = {.struct_size = sizeof s};
kv_status st = kv_get_stats(store, &s);
```

An old program, compiled with the smaller struct, passes a smaller `struct_size`. The new library does not write past that size. The task 8 code does this with `memcpy`.

**Symbol visibility.** When you build a shared library with gcc or clang, compile with `-fvisibility=hidden`. Mark the public functions with `__attribute__((visibility("default")))`. In the `kv` header, the `KV_API` macro does this when `KV_BUILD_SHARED` is defined. Make internal functions `static`, or hide them.

**Version information.** A numeric version in the header and a `kv_version()` function let a program test that the header and the library match. Use semantic versioning for the API. Use a major number for breaking changes, a minor number for additions, and a patch number for fixes. On Linux, a shared library also has a `soname` (for example `libkv.so.1`). The `soname` changes only when the ABI breaks.

## 13. Other API design rules

1. **Make the right thing easy.** Give a function one job. Avoid `bool` flag parameters that change the meaning. Write two functions instead, or use an enum with names.
2. **Avoid long parameter lists.** Put the options in a struct. Pass `const kv_options *`, with designated initializers:

```c
kv_options opt = {.initial_capacity = 64, .max_key_len = 128};
```

   Add the `struct_size` field when the struct can grow.

3. **Callbacks carry a `void *user` pointer** (see `kv_visit_fn`). The library passes the pointer back, and it never touches the pointer.
4. **State which operations are thread-safe.** For example: "A store can be used by one thread at a time. Different stores are independent."
5. **Be exact about null.** State if a pointer can be `NULL`. The C23 `nullptr` is the clear spelling.
6. **Return sizes, counts, and indices as `size_t`.** Use `ptrdiff_t` only for differences.
7. **Write the documentation in the header.** For each function, write what it does, the ownership of each parameter, each error value, and the thread rules. Keep it short and exact.
8. **Test the header from C++, and build with `-Wall -Wextra -Wpedantic -Wstrict-prototypes`.**

## 14. Pointer and string API pitfalls

- `strncpy` does not always write a terminating zero. Prefer `snprintf`, or your own bounded copy with an explicit result.
- A function that takes `(char *buf, size_t n)` must return the needed size or a status. The caller can then detect truncation.
- Never keep a pointer that you got from the old value of `realloc`.
- When a function creates an object and can also fail, the object must not leak on failure. This is the whole point of sections 8 and 9.
- Do not hide an allocation in a getter. A name like `kv_get_copy` tells the caller that it must free the result.

## 15. Putting it together: the `kv` library

These are the public functions (see `src/kv.h`):

| Function | Ownership rule | Errors |
|---|---|---|
| `kv_open(&s)` | caller owns `s` | `KV_ERR_NOMEM`, `KV_ERR_INVALID` |
| `kv_close(s)` | frees `s`. `NULL` is allowed. | none |
| `kv_put(s, k, v, n)` | copies `k` and `v` | `KV_ERR_NOMEM`, `KV_ERR_INVALID` |
| `kv_get(s, k, &v, &n)` | `v` borrowed from the store | `KV_ERR_NOTFOUND`, `KV_ERR_INVALID` |
| `kv_delete(s, k)` | frees the entry | `KV_ERR_NOTFOUND` |
| `kv_clone(src, &out)` | caller owns `out` | `KV_ERR_NOMEM` |
| `kv_load_file(path, &out)` | caller owns `out`. `NULL` on failure. | `KV_ERR_IO`, `KV_ERR_PARSE` |
| `kv_foreach(s, fn, user)` | key and value borrowed during the callback | stops at the first non-zero result |
| `kv_get_stats(s, &st)` | caller allocates `st` | `KV_ERR_INVALID` |

Internals: the store is a growing array of `{key, value, len}` entries, in insertion order. A linear search is enough for this exercise. A hash table could replace the array without any change to the header. This is the benefit of the opaque type.

## Coming from another language

- Java, Python, JavaScript: a garbage collector frees objects. In C, you name an owner for each pointer, and you free the pointer yourself.
- Java: exceptions carry errors up the stack. In C, every call returns its status, and you pass the status up by hand.
- Java: an interface hides the implementation class. An opaque struct pointer does the same in C.

## Project tasks

Work in `project/src/kv.c`. The header, the struct, and the helper functions are given. Each task has a `TODO(n)` comment. All functions compile and return placeholder values, so the tests fail until you finish.

1. **kv_open and kv_close**. Goal: allocate a zeroed store, free everything, and accept `NULL`. Hint: use `calloc`. Free every entry, then the item array, then the store. Test: open and close, `kv_close(NULL)`, and `kv_open(NULL)` returns `KV_ERR_INVALID`. ASan finds leaks.
2. **kv_put**. Goal: copy the key and the value, replace an existing key, grow the array, keep the insertion order, and keep the store unchanged on failure. Hint: allocate all copies first, then change the store. Use `dup_bytes`. Test: 200 entries, a replacement of `k5`, a value that changes after `kv_put`, and bad arguments.
3. **kv_get, kv_delete, kv_count**. Goal: look up a key, remove a key while keeping the order, and count the entries. Hint: `find_index`, then `memmove`. Test: missing keys, a deleted key, and `kv_count`.
4. **kv_strerror and kv_version**. Goal: the exact text for each status, and `100 * major + minor`. Hint: a `switch` with no `default` makes the compiler warn about a missing enum value. Test: the seven strings.
5. **kv_load_file**. Goal: parse `key=value` lines, with one `done:` label for all cleanup. Hint: use `fgets`. A line without a newline that is not the last line is too long. Test: a good file, a line without `=`, an empty key, a 1999-byte line, and a missing file. `*out` must be `NULL` on every failure.
6. **kv_clone**. Goal: a deep copy with `[[gnu::cleanup(kv_autoclose)]]`. Give the copy to `*out` only on success. Hint: set the local variable to `nullptr` after the transfer. Test: the clone survives `kv_delete` and `kv_close` on the source.
7. **kv_foreach**. Goal: visit the entries in insertion order. Stop at the first non-zero result, and return it. Test: the order `c`, `a`, and then `a`, `b` after a delete.
8. **kv_get_stats**. Goal: a versioned struct. Fill only `struct_size` bytes, and keep `struct_size`. Hint: build a full local struct, then `memcpy` the smaller size. Test: a full struct, a struct that holds only `count` (the field after it stays 777), and `struct_size == 0`, which is `KV_ERR_INVALID`.

## Run the tests

```sh
cd solution && make test
```

Expected result for `solution/`: `8 passed, 0 failed`. The test binary is built with AddressSanitizer and UBSan. A leak or an invalid access makes the run fail. Expected result for `project/` at the start: `0 passed, 8 failed`.

## Common mistakes

- You return a pointer into a buffer that the next call overwrites or frees, and you do not document it.
- You free the resources in the wrong order, or you free a resource twice on the error path.
- You forget that the `goto done` path also runs on success. Do not close the object that you just gave to the caller.
- You change a struct in a public header, and you keep the library name and the version.
- You ignore errors from `fclose` and `realloc`.
- You use `p = realloc(p, n)`. When `realloc` fails, you lose `p` and leak it. Use a temporary pointer.

## Going further

- Replace the array with a hash table. The header and the tests must not change.
- Add `kv_options` with `struct_size`, and a `kv_open_ex(const kv_options *, kv **)` function.
- Build `libkv.so` with `-fvisibility=hidden -DKV_BUILD_SHARED`, and list its symbols with `nm -D`.
- Add `[[deprecated]]` to one function, and read the compiler warning.

## Verification status

- `make test` in `solution/` with gcc 14.2.0 (ASan and UBSan, `-O1`): `8 passed, 0 failed`. PASSED.
- `make asan` in `solution/` with gcc 14.2.0: `8 passed, 0 failed`. PASSED.
- `make test CC=clang` in `solution/` with clang 19.1.7: `8 passed, 0 failed`. PASSED.
- `make test` in `project/` with gcc 14.2.0: `0 passed, 8 failed`. As expected for the starter.
- `[[gnu::cleanup(...)]]` compiles and works in gcc 14.2.0 and clang 19.1.7 with `-std=c23`. Observed (the clone test).
- NOT RUN: a build of the shared library with `-fvisibility=hidden` and `nm -D`. A test on Windows or macOS. A test with a compiler that implements the `defer` TS.
- The C17 clause number for `restrict` and the `cleanup` attribute rules are from memory. NOT CHECKED against N3220 and the GCC manual in this module.

## Sources

- https://en.cppreference.com/w/c/language/attributes (checked: C23 attribute list, and `nodiscard` and `deprecated` accept a string).
- https://gcc.gnu.org/projects/c-status.html (checked: `[[nodiscard]]` in GCC 11. `defer` is not listed).
- https://clang.llvm.org/c_status.html (checked: no `defer` TS entry on the page. A C2y list exists.)
- https://www.open-std.org/jtc1/sc22/wg14/www/projects (checked: C23 published as ISO/IEC 9899:2024. `defer` TS 25755 in development, draft N3928.)
- https://en.cppreference.com/w/c/string/byte/strchr (named for the C23 const-generic search functions. NOT fetched.)
- https://gcc.gnu.org/onlinedocs/gcc/Common-Variable-Attributes.html (named for the `cleanup` attribute. The fetch did not return the text, so the rules in section 9 are from memory.)
- ISO/IEC 9899:2018 6.7.4.2 (`restrict`) and 7.5 (`errno`): from memory, not fetched.
- Content without a source is the author's own design. This includes the `kv` design, the status names, and the versioned-struct approach.
