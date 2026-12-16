# Pointers, Arrays and Strings in Modern C

> **Level:** Beginner · **Time:** 6-8 hours · **Tested with:** ISO C23; GCC 14.2.0 and Clang 19.1.7 (`-std=c23`)

## Before you start

- You can compile and run a C program with `gcc -std=c23` and read compiler warnings.
- You can write a function with parameters and a return value, and a `for` loop, in any language.
- You know what an array and a string are in some language.
- You know that variables live in memory and that memory has addresses.


## What you will build
You write five small functions that only use pointers: swap two integers, find the largest value in a range, reverse a string in place, split a string at a delimiter, and free the result. A demo program calls them, and a test program checks every rule, including empty input and `nullptr`.


## What you will learn
- Declare pointers and read C declarations, including `const` pointers.
- Use `&`, `*` and `->` correctly and explain what each does.
- Walk an array with pointer arithmetic and the rules for a valid range.
- Explain array-to-pointer conversion and the cases where it does not happen.
- Pass data to functions by pointer and return a pointer without a dangling result.
- Allocate, return and free an array of strings.
- Use `nullptr` and write code that handles it.


### Setup
You need GCC 13 or newer (or Clang 18 or newer), GNU Make and Valgrind (optional).
```bash
cd project            # or: cd solution
make                  # builds ./demo
make test             # builds and runs tests/test_ptrs.c
make asan             # tests with AddressSanitizer + UBSan
valgrind --leak-check=full ./demo
make clean
```



## 1. Memory, objects and addresses
- A running program sees memory as a long array of bytes. Each byte has an address (a number).
- An object is a region of memory that holds a value. A variable names an object. `int x = 7;` makes an object of type `int` that holds 7.
- `sizeof(type)` and `sizeof expr` give the size of an object in bytes. The result has type `size_t`.
- `char` is 1 byte by definition: `sizeof(char) == 1`. Other sizes depend on the platform (for example `int` is 4 bytes and a pointer is 8 bytes on x86-64 Linux).
- An object that has a type wider than 1 byte has an alignment: its address must be a multiple of a power of two. `_Alignof(type)` gives it. In C23, `alignof` and `alignas` are keywords.
- Where an object lives depends on how you define it:
  - Automatic storage: a local variable. It exists until the block ends.
  - Static storage: a global variable or a `static` local. It exists for the whole run.
  - Allocated storage: `malloc` memory. It exists until you call `free`.
- Source: https://en.cppreference.com/w/c/language/object and https://en.cppreference.com/w/c/language/storage_duration


## 2. What a pointer is
- A pointer is an object whose value is the address of another object (or of a function).
- A pointer has a type. `int *p` is "pointer to int". The type tells the compiler how many bytes to read at that address and how to read them.
```c
int x = 42;
int *p = &x;       /* p holds the address of x */
printf("%d\n", *p); /* 42: read the int that p points to */
*p = 7;            /* x is now 7 */
```
- `&x` is the address-of operator. `*p` is the dereference (indirection) operator. They are inverse: `*&x` is `x`.
- The `*` in a declaration is part of the declarator, not of the type name. This is why `int *a, b;` makes `a` a pointer and `b` an `int`. Write one declaration per line.
- Print an address with `%p`. The argument must be a `void *`:
```c
printf("%p\n", (void *)p);
```
- A pointer value is not an integer. The type `uintptr_t` (in `<stdint.h>`, optional) can hold a pointer value as an integer. Use it only for low-level code.
- Source: https://en.cppreference.com/w/c/language/pointer


## 3. The null pointer and `nullptr` (C23)
- A null pointer points to no object. It is the "no value" marker for pointers. Reading or writing through it is undefined behavior (in practice, a crash on most systems).
- Before C23 you wrote `NULL` or `0`. C23 adds the keyword `nullptr`. It has type `nullptr_t` (in `<stddef.h>`) and converts to every pointer type.
```c
int *p = nullptr;
if (p == nullptr) { /* no object */ }
if (!p)           { /* same test: a null pointer is false */ }
```
- `nullptr` does not convert to an integer type, except to `bool` (it gives `false`). `int n = nullptr;` is an error. This removes the old mistake where `NULL` was defined as `0` and picked the wrong overload or variadic argument.
- When you pass a null pointer to a variadic function such as `printf` for a `%p`, cast it: `(void *)nullptr`.
- A pointer you did not initialize has an indeterminate value. Reading it is a bug. Always initialize: `int *p = nullptr;`.
- A freed pointer still holds its old address. It is "dangling". Set it to `nullptr` after `free`.
- Source: https://en.cppreference.com/w/c/language/nullptr


## 4. Pointer arithmetic
- You can add an integer to a pointer. The result moves in units of the pointed-to type, not bytes:
```c
int a[4] = {10, 20, 30, 40};
int *p = a;        /* points to a[0] */
p = p + 2;         /* now points to a[2], 8 bytes further */
printf("%d\n", *p); /* 30 */
```
- `a[i]` is defined as `*(a + i)`. This is why `i[a]` also compiles. Do not write it.
- Subtracting two pointers into the same array gives the distance in elements. The type is `ptrdiff_t` (signed, in `<stddef.h>`). Print it with `%td`.
```c
const int *begin = a;
const int *end = a + 4;
ptrdiff_t n = end - begin;   /* 4 */
```
- Valid pointer values: a pointer into an array, or one element past the last element (the "one-past-the-end" pointer). You can compare and subtract the one-past pointer. You must not dereference it. Any other pointer outside the array is undefined behavior, even if you do not dereference it.
- Compare pointers with `<` and `>` only when they point into the same array. `==` and `!=` work on any two pointers of compatible types.
- You cannot do arithmetic on `void *` in standard C (GCC allows it as an extension). Cast to `unsigned char *` to step by bytes.
- A range `[begin, end)` is the standard way to pass a sequence in C: `begin` points to the first element and `end` points one past the last. An empty range has `begin == end`. `find_max` in this module takes such a range.
```c
for (const int *p = begin; p != end; p++) {
    use(*p);
}
```
- Use `!=` against `end` in the loop test, not `<`. Both work in an array, but `!=` states the intent.
- Source: https://en.cppreference.com/w/c/language/operator_arithmetic#Pointer_arithmetic


## 5. Arrays are not pointers
- An array is a fixed block of elements. `int a[4]` is 4 ints in a row. `sizeof a` is 16 (4 times `sizeof(int)`).
- A pointer is one address. `sizeof p` is the size of the address (8 on x86-64).
- In most expressions the name of an array "decays" to a pointer to its first element. The array type is converted to the pointer type. The length is lost.
- The three places where an array does not decay: it is the operand of `sizeof`, the operand of unary `&`, or a string literal that initializes a `char` array. (Also operands of `_Alignof` and `typeof`.)
```c
int a[4];
sizeof a;       /* 16: no decay */
sizeof &a[0];   /* 8: pointer size */
int (*pa)[4] = &a;   /* &a has type "pointer to array of 4 int" */
int *p = a;     /* decay: p points to a[0] */
```
- A parameter written as an array is really a pointer. These three declarations are the same:
```c
void f(int a[10]);
void f(int a[]);
void f(int *a);
```
  Inside `f`, `sizeof a` is the pointer size. Always pass the length in another parameter. The compiler warns about `sizeof` on such a parameter (`-Wsizeof-array-argument`).
- The form `void f(int a[static 4]);` tells the compiler that the caller gives at least 4 elements. The compiler can warn when a smaller array is passed. It is not checked at run time.
- The length expression in a parameter can name an earlier parameter: `void f(size_t n, int a[n]);`. This documents the size. GCC and Clang check it with `-Wvla` or `-Warray-bounds` in some cases.
- To get the element count of a real array, use `sizeof a / sizeof a[0]`. This works only where `a` is an array, not a pointer. C23 has no standard `countof`. (The standard committee has added `_Countof` in a later draft. Do not use it yet.)
- Arrays cannot be assigned or compared with `=` or `==`. Use `memcpy`, `memcmp`, or put the array in a `struct` (a struct can be assigned).
- A function cannot return an array. It can return a pointer to static or allocated storage, or fill an array the caller gives.
- Source: https://en.cppreference.com/w/c/language/array


## 6. Pointers to arrays and 2D arrays
- `int (*p)[4]` is a pointer to an array of 4 ints. Adding 1 to it moves 16 bytes.
- A 2D array `int m[3][4]` is an array of 3 arrays of 4 ints, stored row by row. `m[i][j]` is `*(*(m + i) + j)`. The name `m` decays to `int (*)[4]`.
```c
void print_row(const int (*m)[4], size_t row)
{
    for (size_t j = 0; j < 4; j++) {
        printf("%d ", m[row][j]);
    }
}
```
- An array of pointers `int *rows[3]` is a different thing: each element is a pointer and can point to a row of any length. The array of strings `char *argv[]` is this kind.
- Variable length arrays (VLAs) have a length that is known only at run time: `int v[n];`. C99 added them, C11 made VLA objects optional (`__STDC_NO_VLA__`). Variably modified types in parameters are useful: `void f(size_t n, size_t m, int a[n][m]);`. VLA objects can overflow the stack. Prefer `malloc` for large or user-controlled sizes. Do not use a VLA with a size from input.
- Source: https://en.cppreference.com/w/c/language/array (VLA section) and https://en.cppreference.com/w/c/language/declarations


## 7. `const` and pointers
There are four kinds. Read the declaration from the name to the left:
```c
int *p;              /* p is a pointer to int */
const int *p;        /* p is a pointer to a const int: you cannot change *p, you can change p */
int *const p;        /* p is a const pointer to int: you can change *p, you cannot change p */
const int *const p;  /* both are fixed */
```
- `const int *` and `int const *` are the same. The `*` splits the meaning.
- Use `const T *` for every pointer parameter that the function only reads. It documents the intent and lets the caller pass a `const` object. `find_max` takes `const int *` and returns `const int *`.
- A `const` object that you change through a cast has undefined behavior.
- Converting `T *` to `const T *` is implicit and safe. Converting `T **` to `const T **` is not allowed, because it could let you store a `const` pointer in a non-`const` one. A cast is needed. Take care.
- Source: https://en.cppreference.com/w/c/language/const


## 8. Reading complex declarations
Use the "spiral" idea: start at the name, go right when you can, then left, and respect the parentheses.
```c
int *a[3];          /* a: array of 3 pointers to int */
int (*b)[3];        /* b: pointer to array of 3 int */
int *f(void);       /* f: function returning pointer to int */
int (*g)(int);      /* g: pointer to function taking int, returning int */
int (*h[4])(int);   /* h: array of 4 pointers to function */
char *const *s;     /* s: pointer to const pointer to char */
```
- Use a `typedef` to make a complex type readable:
```c
typedef int (*binary_op)(int, int);
binary_op op = add;
```
- Use the tool `cdecl` (or `cdecl.org`) when you are not sure.
- Source: https://en.cppreference.com/w/c/language/declarations


## 9. Passing by pointer: out parameters and swap
- C passes every argument by value. A function gets a copy. To let a function change the caller's object, pass its address.
```c
void swap_ints(int *a, int *b)
{
    int tmp = *a;
    *a = *b;
    *b = tmp;
}

int x = 1, y = 2;
swap_ints(&x, &y);
```
- Out parameters: a function that returns a status can write its result through a pointer: `bool parse(const char *s, int *out);`. Document if the pointer may be `nullptr`.
- Aliasing: `swap_ints(&x, &x)` is legal and must not break. The version above is safe.
- The `restrict` qualifier promises the compiler that, during the call, an object reached through this pointer is not reached through another pointer. `memcpy` has `restrict` parameters, so it is undefined for overlapping ranges. `memmove` handles overlap. Use `restrict` only when you are sure.
- Source: https://en.cppreference.com/w/c/language/restrict


## 10. Pointer lifetime errors
Four classic errors. Each is undefined behavior.
1. Uninitialized pointer: `int *p; *p = 1;`.
2. Null dereference: `int *p = nullptr; *p = 1;`.
3. Dangling pointer to a local:
```c
int *bad(void)
{
    int local = 5;
    return &local;   /* local ends when bad returns */
}
```
   GCC warns (`-Wreturn-local-addr`, on by default). Return a value, fill a caller buffer, or allocate.
4. Use after free: `free(p); *p = 1;`. Also double free.
- Out-of-range access is also undefined: `a[4]` when `a` has 4 elements, or a pointer moved before the start.
- Tools that find these: compiler warnings, `-fsanitize=address,undefined`, `valgrind`. Run them on every test.
- Do not rely on a crash. A bad pointer can silently change data.
- Source: https://en.cppreference.com/w/c/language/behavior (undefined behavior list)


## 11. Strings are arrays of char
- A string is a `char` array with a zero byte at the end. `"hi"` has 3 bytes: `'h'`, `'i'`, `'\0'`.
- `char s[] = "hi";` makes a modifiable array of 3 bytes and copies the literal into it.
- `char *s = "hi";` makes a pointer to the string literal. The literal lives in read-only memory on most systems. Writing to it is undefined behavior. Write `const char *s = "hi";`.
```c
char a[] = "hello";       /* sizeof a == 6, you may change a[0] */
const char *b = "hello";  /* sizeof b == 8, you must not change *b */
```
- C23 gives `strdup` and `strndup` (in `<string.h>`) that allocate a copy.
- The length of a string is `strlen(s)` and it counts to the zero byte. It runs forever if the zero byte is missing. Each `strlen` call walks the string: do not call it in a loop condition.
- `strcpy`, `strcat` and `sprintf` do not check size. Use `snprintf` or `memcpy` with a known length.
- Two pointers to equal text are not equal. Compare text with `strcmp`.
- Pointer-walk idiom for a string:
```c
size_t length(const char *s)
{
    const char *p = s;
    while (*p != '\0') {
        p++;
    }
    return (size_t)(p - s);
}
```
- Source: https://en.cppreference.com/w/c/language/string_literal and https://en.cppreference.com/w/c/string/byte


## 12. Reversing a string with two pointers
```c
void str_reverse(char *s)
{
    if (s == nullptr) {
        return;
    }
    char *end = s;
    while (*end != '\0') {
        end++;
    }
    if (end == s) {
        return;              /* empty string */
    }
    end--;                   /* last character */
    while (s < end) {
        char tmp = *s;
        *s++ = *end;
        *end-- = tmp;
    }
}
```
- Two pointers move toward each other and stop when they meet. Both stay inside the array, so the rules in section 4 hold.
- The guard for the empty string matters: `end--` on an empty string moves the pointer before the array. That is undefined behavior.
- `*s++ = x` means: store `x` in `*s`, then move `s`. The postfix `++` has higher precedence than `*`, and it returns the old pointer value.


## 13. `void *`, casts and byte access
- `void *` is a pointer to an object of unknown type. Any object pointer converts to `void *` and back without a cast and without loss. You cannot dereference it or do arithmetic on it.
- `malloc` returns `void *`. In C you do not cast the result (this is different from C++). The cast adds no safety and can hide a missing `#include <stdlib.h>` in old code.
- Use `unsigned char *` to read the bytes of any object. This is allowed by the aliasing rules. Other casts between pointer types are dangerous: reading a `float` through an `int *` breaks the rule that an object is accessed only through its type (the "strict aliasing rule"). Use `memcpy` to copy bytes between types. The compiler turns it into a plain move.
```c
float f = 1.5f;
uint32_t bits;
memcpy(&bits, &f, sizeof bits);
```
- Alignment: converting `char *` to `int *` can make a pointer that is not aligned. Using it is undefined behavior (and a fault on some CPUs).
- Callback functions use `void *` for user data. The caller knows the real type.
- Source: https://en.cppreference.com/w/c/language/object (effective type) and https://en.cppreference.com/w/c/memory/malloc


## 14. Function pointers
- A function name converts to a pointer to the function. You call through the pointer with `p(args)` or `(*p)(args)`.
```c
static int by_value(const void *a, const void *b)
{
    int x = *(const int *)a;
    int y = *(const int *)b;
    return (x > y) - (x < y);
}

int v[] = {3, 1, 2};
qsort(v, 3, sizeof v[0], by_value);
```
- `qsort` and `bsearch` (in `<stdlib.h>`) take a comparison function. It returns negative, zero or positive. Do not return `x - y`: it can overflow.
- Use a `typedef` for function pointer types. A function pointer cannot convert to `void *` in standard C.
- A table of function pointers makes a simple dispatch: `static const struct { const char *name; handler fn; } table[] = {...};`.
- Source: https://en.cppreference.com/w/c/language/pointer#Pointers_to_functions and https://en.cppreference.com/w/c/algorithm/qsort


## 15. Allocating an array of strings (`str_split`)
The function returns a heap array of heap strings. The caller owns the memory and must free it with `str_split_free`.
```c
char **str_split(const char *s, char delim, size_t *count)
{
    size_t n = 1;
    for (const char *p = s; *p != '\0'; p++) {
        if (*p == delim) {
            n++;
        }
    }
    char **tokens = calloc(n, sizeof *tokens);
    /* ... for each token: malloc(len + 1), memcpy, terminate ... */
}
```
- Rule: `n` delimiters make `n + 1` tokens, including empty ones. `"a,,b"` gives 3 tokens, `""` gives 1 empty token.
- Write `sizeof *tokens`, not `sizeof(char *)`. The expression stays right if the type changes.
- Use `calloc` for the pointer array. All pointers start as `nullptr`, so a cleanup after a failure can free the filled entries safely.
- Check every allocation. On failure, free what you allocated, set `*count` to 0, and return `nullptr`.
- Copy a token with `memcpy(dst, start, len)` and write the `'\0'` yourself. The token is not a string in the source (no zero byte after it).
- The second step of ownership is the free function. It frees each token and then the array. It accepts `nullptr`, as `free(nullptr)` does.
- Do not do `start = end + 1` when `*end == '\0'`: that pointer is past the one-past-the-end position and is undefined to form.
- Source: https://en.cppreference.com/w/c/memory/calloc and https://en.cppreference.com/w/c/memory/free


## 16. Pointers and `struct` (short)
- A pointer to a struct uses `->` to reach a member: `p->x` is `(*p).x`.
- `sizeof *p` is the right size for `malloc(sizeof *p)`.
- A struct can contain a pointer to another struct of the same type (a linked list node):
```c
struct node {
    int value;
    struct node *next;
};
```


## 17. Common pointer idioms
- Pointer and length: `(const char *buf, size_t len)`. Strong and safe for data that may hold zero bytes.
- Begin and end: `(const T *begin, const T *end)` for a range.
- Sentinel: a string ends with `'\0'`. An array of pointers can end with `nullptr` (`argv`).
- Opaque pointer: a header declares `typedef struct thing thing;` and the `.c` file defines the struct. The caller holds only a pointer.
- Return a pointer into an existing object (like `find_max`) when you want the position, not only the value. The result is valid while the object lives.
- Check arguments at the start of a public function. Say in a comment or header if `nullptr` is allowed.


## Coming from another language
- Java, Python, JavaScript: object variables are references that you cannot do arithmetic on and that the runtime keeps valid. A C pointer is a raw address. C does not check its validity.
- In those languages, arrays know their length. A C array pointer does not.
- In those languages, `null` is a runtime check. In C, using `nullptr` is undefined behavior, not an exception.


## Project tasks
1. `swap_ints` (`TODO(1)`). Swap two ints through pointers. Hint: use one temporary. Tests: swap two variables, then swap one variable with itself.
2. `find_max` (`TODO(2)`). Return a pointer to the largest element of `[begin, end)`, or `nullptr` for an empty range; on a tie return the first. Hint: start with `best = begin` and loop from `begin + 1`. Tests: compare the returned pointer with the address of the right element, one element, negative numbers, empty range.
3. `str_reverse` (`TODO(3)`). Reverse in place using pointers only. Hint: find the end pointer first; guard the empty string and `nullptr`. Tests: odd length, even length, one character, empty, a string with a space, `nullptr`.
4. `str_split` (`TODO(4)`). Split at a delimiter into a heap array of heap strings; empty tokens count; `*count` is set. Hint: count delimiters first; use `calloc`; free partial work on failure. Tests: three tokens, empty tokens in the middle and at the end, empty string, no delimiter, `nullptr` arguments.
5. `str_split_free` (`TODO(5)`). Free each token, then the array; accept `nullptr`. Tests: the sanitizer run (`make asan`) reports a leak if you forget a token; the plain test also frees `nullptr`.


## Run the tests
```bash
cd solution
make test
```
Expected: `34 passed, 0 failed`. In `project/` the starter fails until you finish the tasks (`8 passed, 10 failed` with the first required check aborting the test function). Run `make asan` to also detect leaks and invalid reads.


## Common mistakes
- You return the address of a local variable.
- You use `sizeof` on an array parameter. It gives the pointer size.
- You compare strings with `==`, or modify a string literal.
- You forget the byte for `'\0'` when you allocate a copy: `malloc(strlen(s))` is one byte too short.
- You write `p++` on a pointer after `free(p)` or after the end of the range plus one.
- You write `sizeof(p)` for the size of the data behind `p`.
- You change `const` data with a cast.


## Going further
- Write `str_join(char **tokens, size_t count, char delim)` and test that `join(split(x)) == x`.
- Write `bsearch`-based lookup with a comparison function for strings (`const char *const *`).
- Write a function with the parameters `(size_t rows, size_t cols, int m[rows][cols])` that transposes a matrix into a new heap array.
- Run `make asan` and break `str_split_free` on purpose. Read the leak report.


## Verification status
Run on 2026-12-14 with GCC 14.2.0, Clang 19.1.7, Valgrind (Debian, glibc 2.41):
- `cd solution && make test`: `34 passed, 0 failed`, no warnings with `-std=c23 -Wall -Wextra -Wpedantic`.
- `cd solution && make asan`: `34 passed, 0 failed`, no sanitizer report.
- `cd solution && valgrind -q --leak-check=full ./demo`: no errors, no leaks.
- `cd project && make test`: builds with no error, tests fail as designed (`8 passed, 10 failed`).
- `diff -r solution/tests project/tests`: identical.
- NOT RUN: GCC 15 and Clang 20. The code does not use anything newer than C23 as in GCC 13/Clang 18.
- The claims about `_Countof` (not in C23) and the VLA status in C23 are from my memory of the standard drafts and are NOT checked against N3220. Check them before you rely on them.


## Sources
Checked with WebFetch on 2026-12-14:
- https://en.cppreference.com/w/c/23: C23 list (`nullptr`, `constexpr`, `typeof`, `auto`, `static_assert`).
- https://gcc.gnu.org/projects/c-status.html: GCC version for `nullptr` (13) and others.
Listed, not fetched (unchecked by me; the code was tested, the claims about the standard were not):
- https://en.cppreference.com/w/c/language/pointer
- https://en.cppreference.com/w/c/language/nullptr
- https://en.cppreference.com/w/c/language/array
- https://en.cppreference.com/w/c/language/const
- https://en.cppreference.com/w/c/language/restrict
- https://en.cppreference.com/w/c/language/declarations
- https://en.cppreference.com/w/c/language/string_literal
- https://en.cppreference.com/w/c/language/storage_duration
- https://en.cppreference.com/w/c/language/object
- https://en.cppreference.com/w/c/language/behavior
- https://en.cppreference.com/w/c/language/operator_arithmetic
- https://en.cppreference.com/w/c/algorithm/qsort
- https://en.cppreference.com/w/c/memory/malloc, https://en.cppreference.com/w/c/memory/calloc, https://en.cppreference.com/w/c/memory/free
- https://www.open-std.org/jtc1/sc22/wg14/www/docs/n3220.pdf (C23 draft)
My own design: the function set, the token rules for `str_split`, the tests.

Content without a source is the author's own design.
