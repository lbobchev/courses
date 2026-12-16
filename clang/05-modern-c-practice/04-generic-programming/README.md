# Generic Programming in C: `_Generic`, Macros, and `void *` Containers

> **Level:** Intermediate · **Time:** 5-6 hours · **Tested with:** ISO C23; gcc 14.2 and clang 19 (`-std=c23`); AddressSanitizer and UBSan

## What you will build

You build a small toolbox of generic code in C. The toolbox has these parts:

- a typed vector that a macro generates for any element type,
- type-dispatching macros (`MAX`, `ABS`, `TYPE_NAME`),
- a counting macro for variable arguments,
- a table of colors from one X-macro list,
- an intrusive linked list that uses `container_of`,
- a hash map that stores keys and values of any size.

Two small macros then give the hash map a type-safe front.

## What you will learn

- Choose between `_Generic`, macros, and `void *` for a generic interface.
- Write macros that evaluate each argument one time, and that work in every statement context.
- Generate typed containers with a macro, and keep full type checking.
- Describe a table once with an X-macro, and expand the table in many forms.
- Build an intrusive container with `container_of`, and explain why it needs no allocation.
- Store values of an unknown type in a `void *` container, with the correct size and alignment.

## Before you start

Prerequisites (skills):

- You can write functions that take pointers and `size_t` values.
- You can allocate and free memory with `malloc`, `realloc`, and `free`.
- You know what a function pointer is, and how to call one.
- You know what a C preprocessor macro with parameters is.
- You can read a `Makefile` with the targets `all`, `test`, `asan`, and `clean`.

Setup:

1. Install the tools. You need `gcc` 13 or newer, or `clang` 19 or newer. You also need `make`.
2. Run these commands in the `solution` folder or the `project` folder.

```sh
cd solution          # or: cd project
make test            # AddressSanitizer + UBSan build, runs the 10 tests
make asan
make clean
```

3. To use another compiler, run `make test CC=clang`.

## 1. Why generic code is hard in C

C has no templates and no generics. A function has one type signature. To write one algorithm for many types, you have four tools. Each tool has a cost.

| Tool | Type safety | Speed | Cost |
|---|---|---|---|
| `void *` and a size | none (the compiler cannot check) | indirect calls and copies | easy to misuse |
| Function-like macros | none by themselves | inline | hard to debug, no scope |
| `_Generic` (C11) | selects by type at compile time | inline | needs one function per type |
| Macro that generates code per type | full | inline | code size, hard to read |

You often combine these tools. For example, a macro generates typed functions with full checking. A `_Generic` macro then gives one name to all of them.

## 2. `_Generic`: selection by type (C11)

Syntax:

```c
_Generic(controlling-expression, type-name: expression, ..., default: expression)
```

Rules (source: https://en.cppreference.com/w/c/language/generic; C23 clause 6.5.1.1):

- The controlling expression is **not evaluated**. Only its type is used.
- Its type goes through lvalue conversion. Top-level `const`, `volatile`, and `_Atomic` are dropped. Arrays and functions become pointers. So `"abc"` matches `char *`, not `char[4]`. A `const float` matches `float`.
- No two type names in the list can be compatible. At most one `default` is allowed.
- Each type name must be a complete object type that is not variably modified.
- If no entry matches, and there is no `default`, the program does not compile.
- The result has the type, the value, and the category of the chosen expression. Only the chosen expression is evaluated.
- The unchosen expressions must still be valid code. The compiler checks them, but does not run them.

```c
#include <stdio.h>

#define TYPE_NAME(x) _Generic((x), \
    int: "int",                    \
    double: "double",              \
    char *: "char *",              \
    default: "other")

int main(void)
{
    printf("%s %s %s\n", TYPE_NAME(1), TYPE_NAME(2.0), TYPE_NAME("text"));
    return 0;
}
```

Output: `int double char *`.

Details you must know:

- A character constant such as `'a'` has type `int` in C. (In C++, it has type `char`.) So `TYPE_NAME('a')` gives `"int"`.
- `bool` is a keyword in C23. So `TYPE_NAME(true)` selects the `bool` entry. Before C23, `true` is the `int` constant 1.
- To match `char` pointers, both `char *` and `const char *` can be listed.
- A `struct` type needs its own entry. Each new type that you add must be added to each `_Generic` list.

**Dispatch to functions.** The controlling expression is not evaluated. So you can pick a function, and then call it with the arguments. Each argument is evaluated once, in the call.

```c
static inline int max_int(int a, int b) { return a > b ? a : b; }
static inline double max_double(double a, double b) { return a > b ? a : b; }

#define MAX(a, b) _Generic((a) + (b), \
    int: max_int,                     \
    double: max_double)((a), (b))
```

The expression `(a) + (b)` in the controlling expression gives the type that the usual arithmetic conversions produce. So `MAX(1, 2.5)` selects `max_double`. Nothing in `(a) + (b)` is evaluated. In the call `(...)((a), (b))`, each argument appears once.

Test of single evaluation (task 2):

```c
int calls = 0;
int next(void) { return ++calls; }
int m = MAX(next(), 0);     /* calls == 1 */
```

Compare this with the common wrong macro:

```c
#define MAX_BAD(a, b) ((a) > (b) ? (a) : (b))
MAX_BAD(next(), 0)           /* next() may run twice */
```

**Selecting a value, not a function.** The `TYPE_NAME` macro above selects string literals. The same idea can select `printf` format strings by type:

```c
#define FMT(x) _Generic((x), int: "%d\n", double: "%f\n", char *: "%s\n")
#define PRINT(x) printf(FMT(x), (x))
```

**Limits.** `_Generic` selects only on type. It cannot loop over types. It cannot read the members of a struct. For C2y, WG14 papers discuss extending `_Generic`, for example with a type as the controlling operand. This module did NOT confirm this. Read https://www.open-std.org/jtc1/sc22/wg14/ before you use it.

## 3. `typeof` and `typeof_unqual` (C23)

`typeof(expr-or-type)` gives the type of an expression or of a type name. `typeof_unqual` drops the qualifiers. In C23, both are standard. gcc 13 and clang 16 support them. Sources: https://gcc.gnu.org/projects/c-status.html and https://clang.llvm.org/c_status.html

```c
#define SWAP(a, b)                \
    do {                          \
        typeof(a) swap_tmp_ = (a); \
        (a) = (b);                \
        (b) = swap_tmp_;          \
    } while (0)
```

- `typeof(a)` does not evaluate `a`, except when its type is a variable length array.
- `typeof(a)` keeps `const` and `volatile`. So `typeof` of a `const int` variable gives `const int`, and then `swap_tmp_` cannot be assigned to. For a temporary that you only read, this is fine.
- Use `typeof_unqual` to get a writable local of the same type.

Before C23, `typeof` was available as `__typeof__`, a GNU extension.

## 4. Macro hygiene

A macro is a text replacement. The rules below prevent the usual bugs. Check each macro that you write against this list.

1. **Put parentheses around every use of a parameter**, for example `((a) > (b))`. Otherwise, `MAX(x, y + 1)` changes its meaning because of operator precedence.
2. **Put parentheses around the whole expression**, for example `#define DOUBLE(x) ((x) * 2)`.
3. **Evaluate each argument once.** `MAX(i++, j)` must not increment `i` twice. Use `_Generic` dispatch to a function, or `typeof` temporaries inside a statement macro.
4. **Wrap a statement macro in `do { ... } while (0)`.** This makes the macro act as one statement. So `if (c) SWAP(a, b); else ...` compiles. A bare `{ ... }` block breaks before `else`.
5. **Use unusual names for temporaries**, such as `swap_tmp_`. Then they do not hide a variable of the caller. In `SWAP(tmp, other)`, a temporary named `tmp` would break the swap.
6. **Do not end a statement macro with `;`.** The caller writes the semicolon.
7. **Prefer `static inline` functions** when one type is enough. A function has a scope, a type, and a debugger symbol.
8. **Do not hide `return`, `break`, `continue`, or `goto` in a macro**, unless the name says so. An example is `RETURN_IF_ERROR`.
9. **Watch the commas in arguments.** `MACRO(f(a, b))` is fine, because of the parentheses. `MACRO(int a, b)` is two arguments. Braces and brackets do not protect commas.
10. **Use `static_assert`** (a C23 keyword) to check type assumptions at compile time:

```c
static_assert(sizeof(int) == 4, "int must be 32 bits");
```

Array length macro:

```c
#define ARRAY_LEN(a) (sizeof(a) / sizeof((a)[0]))
```

The macro is wrong for a pointer parameter, because a parameter `int a[]` is an `int *`. Use the macro only for real arrays. GNU code adds a check with `__builtin_types_compatible_p`. This check is not portable.

Statement expressions (`({ ... })`) are a GNU extension. They solve double evaluation in expression macros, but the code is not ISO C. This module uses `_Generic` and `typeof`, which are standard in C23.

## 5. Variadic macros and `__VA_OPT__` (C23)

A macro with `...` takes any number of arguments. `__VA_ARGS__` names those arguments (C99). `__VA_OPT__(content)` expands to `content` only if the variadic part is not empty (C23). Source: https://en.cppreference.com/w/c/preprocessor/replace

```c
#define LOG(fmt, ...) fprintf(stderr, fmt __VA_OPT__(,) __VA_ARGS__)

LOG("start\n");            /* fprintf(stderr, "start\n"); */
LOG("n=%d\n", 5);          /* fprintf(stderr, "n=%d\n", 5); */
```

Before C23, the portable fix was awkward. You used `fmt, ##__VA_ARGS__`, which is a GNU extension. Or you used a macro that takes the format in `__VA_ARGS__`. Use `__VA_OPT__` in new code. gcc and clang support it in C23 mode. This module did not check the exact version.

**Counting arguments** (task 5):

```c
#define ARG_COUNT(...) ARG_COUNT_(__VA_ARGS__ __VA_OPT__(,) 5, 4, 3, 2, 1, 0)
#define ARG_COUNT_(a, b, c, d, e, n, ...) n
```

Trace: `ARG_COUNT(x, y)` becomes `ARG_COUNT_(x, y, 5, 4, 3, 2, 1, 0)`. Then `a=x`, `b=y`, `c=5`, `d=4`, `e=3`, and `n=2`. With no argument, the list is `5, 4, 3, 2, 1, 0`, and `n` is 0. This works for 0 to 5 arguments.

The `#` operator makes a string (`#x`). The `##` operator joins tokens (`a##b`). The arguments of `#` and `##` are not macro-expanded first. To expand the arguments first, use a second macro level:

```c
#define STR_(x) #x
#define STR(x) STR_(x)
#define VERSION 3
const char *s = STR(VERSION);   /* "3" */
```

`__COUNTER__` is a counter macro. clang and gcc offer it as an extension. It is a C2y item (N3457, draft, not yet standard). clang lists support from version 22 on https://clang.llvm.org/c_status.html.

## 6. Macros that generate types and functions

A macro can write a whole typed container. The result is as fast as hand-written code, and the compiler checks all types.

```c
#define VEC_DEFINE(T, NAME)                                           \
    typedef struct { T *data; size_t len; size_t cap; } NAME;         \
    [[maybe_unused]] static inline bool NAME##_push(NAME *v, T x)     \
    {                                                                 \
        if (v->len == v->cap) {                                       \
            size_t new_cap = v->cap == 0 ? 4 : v->cap * 2;            \
            size_t bytes;                                             \
            if (ckd_mul(&bytes, new_cap, sizeof(T))) { return false; } \
            T *grown = realloc(v->data, bytes);                       \
            if (grown == nullptr) { return false; }                   \
            v->data = grown;                                          \
            v->cap = new_cap;                                         \
        }                                                             \
        v->data[v->len++] = x;                                        \
        return true;                                                  \
    }

VEC_DEFINE(int, intvec)
VEC_DEFINE(double, dvec)
```

Notes:

- `NAME##_push` joins the prefix to the function name. Two uses with different names give different types and different functions.
- The type name must be a single token. For a pointer or a struct, first write a `typedef`, for example `typedef struct point point; VEC_DEFINE(point, pointvec)`.
- `[[maybe_unused]] static inline` avoids warnings for functions that you do not call.
- Use `ckd_mul` (from `<stdckdint.h>`) for the size, so that the byte count cannot overflow.
- Use `realloc` through a temporary pointer. If `realloc` fails, the old pointer is still valid.
- On error, return `false` and leave the vector unchanged.

Usage:

```c
intvec v = {};
for (int i = 0; i < 10; i++) {
    if (!intvec_push(&v, i)) { /* handle out of memory */ }
}
int last = v.data[v.len - 1];
free(v.data);
```

`intvec_push(&v, "text")` gives a compile-time warning or error, because the argument type is `int`. A `void *` vector cannot give you this check.

The drawbacks are these. Error messages point into the macro. The code is duplicated for each type. A debugger shows the expanded lines. Keep the macro body short. Move the common work into a non-generic function that takes `size_t elem_size`:

```c
bool vec_reserve_raw(void **data, size_t *cap, size_t elem_size, size_t needed);
```

The generated function then calls this function. This reduces the code for each type to a few lines.

## 7. X-macros

An X-macro keeps a table in one place. It expands the table more than once, with different definitions of `X`.

```c
#define COLOR_LIST(X)            \
    X(RED, "red", 0xFF0000)      \
    X(GREEN, "green", 0x00FF00)  \
    X(BLUE, "blue", 0x0000FF)

#define AS_ENUM(id, name, rgb) COLOR_##id,
enum color { COLOR_LIST(AS_ENUM) };

#define AS_NAME(id, name, rgb) [COLOR_##id] = name,
static const char *const names[] = { COLOR_LIST(AS_NAME) };

#define AS_ONE(id, name, rgb) +1
#define COLOR_COUNT (0 COLOR_LIST(AS_ONE))
```

Benefits: one edit adds a color to the enum, the name table, and the count. The tables cannot get out of step. Designated initializers (`[COLOR_##id] = ...`) tie each entry to its enum value.

Rules:

- Name the list macro with a clear prefix. Pass the name of the macro `X` as a parameter. The list does not name a fixed macro, so nested use is possible.
- Use `#undef` on the helper macros at the end of the header or file.
- Keep each row on one logical line, with a backslash. Put the table in a header.
- Use `COLOR_COUNT` with `static_assert(COLOR_COUNT == sizeof names / sizeof names[0], "table size")`.

Use X-macros for enums with names, error code tables, opcode tables, command tables, and register maps.

A different form uses `#include "table.def"` many times. This form gives long entries more room. The macro form is easier to keep in one file.

## 8. `void *` containers

`void *` is the generic pointer in C. Every object pointer converts to `void *` and back, with no cast. The round trip gives the original pointer. A generic container stores bytes and an element size.

The standard library already works this way:

```c
void qsort(void *base, size_t n, size_t size, int (*cmp)(const void *, const void *));
void *bsearch(const void *key, const void *base, size_t n, size_t size,
              int (*cmp)(const void *, const void *));
```

A comparison function:

```c
static int cmp_int(const void *a, const void *b)
{
    int x = *(const int *)a;
    int y = *(const int *)b;
    return (x > y) - (x < y);        /* never subtract: it can overflow */
}
```

Rules for `void *` code:

1. Carry the element size. Use `memcpy` and `memcmp` to move and compare bytes.
2. Do arithmetic on `unsigned char *`, not on `void *`. Arithmetic on `void *` is a GNU extension, not ISO C.
3. Convert back to the real type, using the same type that you stored. Reading an `int` object through a `double *` is UB. See the aliasing rules.
4. The container must give the right alignment. Memory from `malloc` is aligned for any fundamental type (`alignof(max_align_t)`). An offset inside a block is not always aligned. For example, a 4-byte key followed by a `double` value at offset 4 is misaligned. UBSan reports it. Round the offset up to `alignof(max_align_t)`. Task 9 does this. This was a real bug that appeared while this module was written.
5. A callback receives a `void *user` pointer for its context. The library never touches the pointer.
6. A flexible array member holds the payload of a node in the same allocation:

```c
typedef struct node {
    struct node *next;
    uint64_t hash;
    alignas(max_align_t) unsigned char payload[];
} node;

node *n = malloc(sizeof *n + val_off + val_size);
```

`sizeof *n` does not include the flexible array. The `alignas` on the member makes the payload start at an aligned offset.

Type-safety loss: `hmap_put(m, &i, &v)` compiles with any pointer types. Wrap it in typed macros (section 10) or in typed functions.

## 9. Hashing and the generic hash map

A hash map turns a key into a number (a hash). The map uses the number to pick a bucket. Then the map compares keys inside the bucket.

FNV-1a, 64 bit (task 8). The start value is 14695981039346656037 (`0xcbf29ce484222325`). The prime is 1099511628211 (`0x100000001b3`):

```c
uint64_t fnv1a_64(const void *data, size_t len)
{
    const unsigned char *p = data;
    uint64_t h = UINT64_C(14695981039346656037);
    for (size_t i = 0; i < len; i++) {
        h ^= p[i];
        h *= UINT64_C(1099511628211);
    }
    return h;
}
```

The test values are `fnv1a_64("", 0) = 0xcbf29ce484222325`, `fnv1a_64("a", 1) = 0xaf63dc4c8601ec8c`, and `fnv1a_64("foobar", 6) = 0x85944171f73967e8`. The solution code produced these values. They were NOT checked against a second implementation.

FNV-1a is a good teaching hash. It is not safe against an attacker who chooses the keys (hash flooding). For input from outside, use a keyed hash, for example SipHash.

Design of the map in this module:

- Chaining: each bucket holds a singly linked list of nodes.
- A node stores the key bytes and the value bytes in one block. So a `put` makes one allocation.
- The caller gives a hash function and an equality function for the key. This is the `void *` strategy pattern. The algorithm is generic, and the key behavior is a parameter.
- The map doubles the bucket count when `len` reaches three quarters of the bucket count.
- `hmap_get` returns a pointer to the stored value. The pointer stays valid until that key is removed, or until the map is freed. Growing the bucket array moves no node. So the pointer stays valid after a `put` of another key.
- The key hash and the equality function must agree. Equal keys must have equal hashes.
- For string keys, either store a fixed-size buffer as the key (as the test does), or write a map variant that stores a `char *` with an owned copy.

## 10. Typed wrappers with compound literals

A compound literal creates an unnamed object with a type, for example `(int){5}`. Its address can be passed to a function. With `typeof`, a macro can wrap a non-addressable argument (a constant or a function result), and evaluate the argument once:

```c
#define HMAP_PUT(m, k, v) hmap_put((m), &(typeof(k)){(k)}, &(typeof(v)){(v)})
#define HMAP_GET(m, V, k) ((V *)hmap_get((m), &(typeof(k)){(k)}))
```

- `typeof(k)` is only a type here. So the argument `k` is evaluated once, in the initializer.
- `&(typeof(k)){(k)}` has the type of the key. So a key of the wrong type is a visible mistake in the call.
- The compound literal lives until the end of the enclosing block. That is long enough for the call.
- The cast `(V *)` gives the caller a typed pointer. The map does not check that `V` is the stored type. Only a typed container that a macro generates can make that check.

```c
hmap *m = hmap_new(sizeof(int), sizeof(double), hash_int, eq_int);
HMAP_PUT(m, 5, 7.0);
double *p = HMAP_GET(m, double, 5);
```

Pitfall: `HMAP_PUT(m, 5, 7)` stores an `int` in a map whose values are `double`. The call then reads 8 bytes from a 4-byte object, which is UB. A typed generated container avoids this problem. This is the main reason to prefer `VEC_DEFINE`-style containers over `void *` for hot or important code.

## 11. Intrusive containers and `container_of`

An intrusive list stores the link fields inside the user's struct. So the list needs no allocation for each element.

```c
typedef struct list_node {
    struct list_node *prev;
    struct list_node *next;
} list_node;

typedef struct task {
    int id;
    list_node link;       /* the list sees only this field */
} task;
```

To get from the `list_node *` back to the `task *`, subtract the offset of the member:

```c
#define container_of(ptr, type, member) \
    ((type *)((char *)(ptr) - offsetof(type, member)))

task *t = container_of(node, task, link);
```

`offsetof` is in `<stddef.h>`. The pointer arithmetic is valid, because `node` really points into a `task` object.

Design of the list (task 7): a circular doubly linked list with a sentinel node. The empty list has `head.next == &head`. Insert and remove need no special case for the first or the last element:

```c
static void insert_between(list_node *n, list_node *prev, list_node *next)
{
    n->prev = prev;
    n->next = next;
    prev->next = n;
    next->prev = n;
}

void list_remove(list_node *n)
{
    n->prev->next = n->next;
    n->next->prev = n->prev;
    n->prev = nullptr;
    n->next = nullptr;
}
```

Facts:

- One struct can be in many lists at once, if it has many `list_node` members.
- The list code is generic over all element types. It uses no `void *`. The only casts are in `container_of`.
- The lifetime rule: an element must outlive its membership in a list. Remove the element from the list before you free it.
- The Linux kernel uses this pattern for most of its lists.
- `container_of` loses `const`. Write a second macro for `const` pointers if you need one.

## 12. Choosing a technique

| Need | Use |
|---|---|
| One algorithm for 3-5 numeric types, called by name | `_Generic` dispatch to typed functions |
| A container for many element types, in hot code | macro-generated typed container |
| A container where the type is known only at run time | `void *` plus element size |
| A table that feeds several outputs | X-macro |
| A list without an allocation for each element | intrusive list with `container_of` |
| Sort and search with your own order | `qsort` and `bsearch` with a comparator |

Keep generic code small. Test it with at least two different types, and one of them must be a struct. Test it with sanitizers. Alignment and size errors are the common faults.

## Coming from another language

- Java: generics check types at compile time and share one implementation. C macros specialize by text copy. `void *` is like Java's raw `Object` without any checks.
- C++: templates do what `VEC_DEFINE` does, with type checking of the template and better error messages.
- Python, JavaScript: duck typing means any value fits. In C, the compiler must know the size of every object.

## Project tasks

Work in `project/`. Each task has a `TODO(n)` comment. All code compiles. The stubs return placeholders, so the tests fail until you finish.

1. **VEC_DEFINE push and pop** in `src/vec.h`. Goal: grow from 4, then double, with `ckd_mul` and `realloc` through a temporary. Pop into `*out`. Hint: copy the style of `NAME##_at`. Test: 1000 pushes of `int`, `double`, and a struct. Pop. `at` out of range returns `nullptr`. `free` clears the vector.
2. **MAX and ABS** in `src/gmacros.h`. Goal: `_Generic` dispatch with single evaluation. Hint: the controlling expression for `MAX` is `(a) + (b)`. Test: `MAX(1, 2.5)`, unsigned, long, and a call counter that must be 1.
3. **SWAP and ARRAY_LEN**. Goal: `do { } while (0)` with a `typeof` temporary, and a `sizeof` ratio. Test: swap of `int`, `double`, and array elements. `SWAP` inside an `if` and `else` without braces.
4. **TYPE_NAME**. Goal: a `_Generic` with the 15 listed types and `default`. Test: `'a'` gives `"int"`, `true` gives `"bool"`, and an array and a literal give `"char *"`.
5. **ARG_COUNT**. Goal: count 0 to 5 arguments with `__VA_OPT__`. Test: five calls.
6. **Colors X-macro** in `src/colors.h` and `src/colors.c`. Goal: `COLOR_COUNT` and the tables from `COLOR_LIST`. Test: the count is 4, the names, the rgb values, an invalid value, and `color_from_name`.
7. **Intrusive list** in `src/gmacros.h` (`container_of`) and `src/list.c`. Goal: a circular list with a sentinel. Test: the order after `push_front` and `push_back`, `remove`, and a `container_of` round trip.
8. **fnv1a_64** in `src/hmap.c`. Goal: the 64-bit FNV-1a hash. Test: three known values.
9. **hmap** in `src/hmap.c`. Goal: new, put (copy key and value, replace, grow), get, remove, len, and free. Hint: the struct and `val_off` (the aligned value offset) are given. Test: 500 keys, a replace, a remove, and an 8-byte string key. ASan finds leaks. UBSan finds misaligned values.
10. **HMAP_PUT and HMAP_GET** in `src/hmap.h`. Goal: compound literals with `typeof`, with single evaluation. Test: a key from a call counter is evaluated once. A missing key gives `nullptr`.

## Run the tests

```sh
cd solution && make test
```

Expected result for `solution/`: `10 passed, 0 failed`. For `project/` at the start: `0 passed, 10 failed`.

## Common mistakes

- You write `#define MAX(a, b) ((a) > (b) ? (a) : (b))`, and you call it with `i++`.
- You write a statement macro as `{ ... }`, and it breaks `if ... else`.
- You subtract two `int` values in a comparator. The subtraction can overflow.
- You store a value at an unaligned offset inside a byte block, and you read it through a typed pointer.
- You put `static inline` generated functions in a header with no `[[maybe_unused]]`. Some compilers then warn about unused functions.
- You forget that `_Generic` does not match `char[4]`. Array types decay in the controlling expression.
- You pass the address of a short-lived variable to a container that keeps the pointer.

## Going further

- Add `VEC_DEFINE` functions `insert`, `erase`, and `sort` (with `qsort`).
- Write an open-addressing version of `hmap`, and compare its speed with `perf` or with a timer.
- Make `hmap` keep string keys with an owned copy.
- Add a second list membership to `task`, and put one task in two lists.

## Verification status

- `make test` in `solution/` with gcc 14.2.0 (ASan and UBSan, `-O1`, `-Wall -Wextra -Wpedantic`): `10 passed, 0 failed`, no warnings. PASSED.
- `make test CC=clang` in `solution/` with clang 19.1.7: `10 passed, 0 failed`, no warnings. PASSED.
- `make test` in `project/` with gcc 14.2.0 and clang 19.1.7: `0 passed, 10 failed`, no warnings. As expected.
- The alignment error in the first draft of `hmap` (a `double` value after a 4-byte key) was found by UBSan, and fixed with `val_off`. Observed.
- NOT RUN: MSVC and gcc 13. The macros use only C23 features that gcc 13 lists as supported. But the module was built only with gcc 14.2.0 and clang 19.1.7.
- The rule text for `_Generic` and `__VA_OPT__` is from cppreference. NOT CHECKED against N3220.

## Sources

- https://en.cppreference.com/w/c/language/generic (checked: `_Generic` is not evaluated; lvalue conversion of the controlling expression; `"abc"` matches `char *`; no compatible duplicates).
- https://en.cppreference.com/w/c/preprocessor/replace (checked: `__VA_OPT__`, `#`, `##`, empty macro arguments, the GNU comma extension).
- https://gcc.gnu.org/projects/c-status.html (checked: `typeof`, `constexpr`, and `auto` in GCC 13; `nullptr` in GCC 13).
- https://clang.llvm.org/c_status.html (checked: `typeof` in clang 16, `nullptr` in clang 17, `__COUNTER__` N3457 in clang 22 as a C2y item).
- ISO/IEC 9899:2024 clauses 6.5.1.1 and 6.10: clause numbers from cppreference and memory. NOT fetched.
- FNV-1a constants and the FNV test values: the constants are the published FNV 64-bit offset basis and prime, stated from memory. The test values were computed with the solution code only.
- https://www.open-std.org/jtc1/sc22/wg14/ (named for C2y. No claim about a `_Generic` extension was verified.)
- Content without a source is the author's own design. This includes the container designs and the tasks.
