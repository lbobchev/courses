# Heap Memory Management in C: malloc, realloc, free and a Dynamic Array

> **Level:** Beginner · **Time:** 5-7 hours · **Tested with:** ISO C23; GCC 14.2.0, Clang 19.1.7, Valgrind 3.x, AddressSanitizer

## Before you start

- You can read and write C pointers: take an address, dereference, pass a pointer to a function.
- You can write a struct and a function that takes a pointer to it.
- You can compile with `gcc -std=c23 -Wall -Wextra -Wpedantic` and run a program.
- Recap of pointers: a pointer holds an address. `*p` reads the object at that address. `p->x` is `(*p).x`. `nullptr` is the C23 null pointer. Pointer arithmetic moves in units of the element type. A pointer that points to freed or ended storage is dangling.


## What you will build
You build `int_vector`, a growable array of `int` with `init`, `reserve`, `push`, `pop`, `shrink_to_fit` and `destroy`. It grows by doubling, checks size arithmetic for overflow, and never loses its buffer when memory runs out. A test program pushes 1000 numbers, reads them back, destroys the vector, and runs clean under AddressSanitizer and Valgrind.


## What you will learn
- Describe where the stack, the heap, static data and code live in a process.
- Allocate, resize and free memory with `malloc`, `calloc`, `realloc` and `free` and handle every failure.
- Apply the safe `realloc` pattern and the checked size arithmetic of `<stdckdint.h>`.
- Recognize and prevent leaks, double free, use after free, overflow and uninitialized reads.
- Design a type that owns memory with an `init` and a `destroy` function.
- Run a program under AddressSanitizer, UBSan and Valgrind and read their reports.


### Setup
You need GCC 14 or newer (for `<stdckdint.h>`) or Clang 19, GNU Make and Valgrind.
```bash
sudo apt install build-essential valgrind clang
cd project            # or: cd solution
make                  # builds ./demo
make test             # builds and runs tests/test_vector.c
make asan             # tests with AddressSanitizer + UBSan
make valgrind         # tests under Valgrind (leak check)
make clean
```



## 1. The layout of a process
A running Linux process has these regions in its address space:
- Text: the machine code. Read-only, executable.
- Data and BSS: global and `static` variables. Data holds the ones with a non-zero start value. BSS holds the ones that start at zero.
- Heap: memory that you ask for with `malloc`. It grows when you ask for more.
- Memory mappings: shared libraries, large `malloc` blocks (glibc uses `mmap` above a threshold), files.
- Stack: local variables and return addresses of function calls. One stack per thread. Typical limit: 8 MiB for the main thread (`ulimit -s`).
```c
static int counter;                /* BSS: zero at start */
static const char *name = "x";     /* data: the pointer; the text "x" is in read-only data */

void f(void)
{
    int local = 5;                 /* stack */
    int *heap = malloc(sizeof *heap); /* heap block; the pointer `heap` itself is on the stack */
    free(heap);
}
```
- See the layout of a live process: `cat /proc/<pid>/maps`.
- Source: https://man7.org/linux/man-pages/man5/proc_pid_maps.5.html (not fetched) and https://en.cppreference.com/w/c/language/storage_duration


## 2. Storage duration
C names four storage durations:
- Automatic: local variables. They end at the end of their block. The value after that is gone.
- Static: file-scope variables and `static` locals. They live for the whole program.
- Allocated: the memory from `malloc`, `calloc`, `realloc`, `aligned_alloc`. It lives until `free`.
- Thread-local: `thread_local` (a keyword in C23). It lives for the thread.
Rules:
- Never return the address of an automatic variable.
- Large arrays on the stack can overflow it. A 10 MiB local array crashes on an 8 MiB stack. Use the heap for large or variable-size data.
- Source: https://en.cppreference.com/w/c/language/storage_duration


## 3. The allocation functions
All are in `<stdlib.h>`.

| Function | What it does |
|----------|--------------|
| `void *malloc(size_t size)` | Allocates `size` bytes. The content is not set (indeterminate). |
| `void *calloc(size_t n, size_t size)` | Allocates `n * size` bytes, all set to zero. It checks the multiplication for overflow and fails if it overflows. |
| `void *realloc(void *p, size_t size)` | Changes the size of a block. The block can move. The old content is kept up to the smaller of the two sizes. |
| `void free(void *p)` | Releases a block. `free(nullptr)` does nothing. |
| `void *aligned_alloc(size_t align, size_t size)` | Allocates with a stronger alignment. In C17 and C23, `size` must be a multiple of `align`. |
| `void free_sized(void *p, size_t size)` | C23. Like `free`, and you pass the size of the allocation. Not for `aligned_alloc` memory. |
| `void free_aligned_sized(void *p, size_t align, size_t size)` | C23. The same for `aligned_alloc` memory. |

Facts checked on cppreference (see Sources):
- On success `malloc` returns a pointer that is suitably aligned for any type with fundamental alignment. On failure it returns a null pointer.
- `malloc(0)` is implementation-defined. It can return a null pointer or a non-null pointer that you must not dereference but should pass to `free`. A null result for size 0 is not always an error. Avoid zero-size requests.
- `realloc`: if there is not enough memory, the old block is not freed and `realloc` returns a null pointer. On success the old pointer is invalid, even if the block did not move. If `ptr` is null, `realloc` acts like `malloc`.
- C23: `realloc(p, 0)` is undefined behavior. Before C23 it was implementation-defined. Do not use `realloc` to free memory. Call `free`.
- `free_sized(void *ptr, size_t size)` is in `<stdlib.h>`. The reference implementation on cppreference calls `free(ptr)`. Your C library may not have it yet, so this module does not use it.
- `malloc`, `calloc`, `realloc` and `free` are thread-safe. A `free` synchronizes with a later allocation of the same region.


## 4. The rules of a correct allocation
1. Compute the size with `sizeof *p` and let the pointer type guide you:
```c
int *p = malloc(n * sizeof *p);
```
   If you change the type of `p`, the size stays right. Do not write `sizeof(int)`.
2. Do not cast the result of `malloc`. A `void *` converts to any object pointer in C. (C++ needs a cast. C does not.)
3. Check for `nullptr` before you use the result.
4. Check that `n * sizeof *p` does not overflow. A wrapped size gives a small block and later writes go past the end. Use `calloc(n, sizeof *p)` (it checks) or `<stdckdint.h>`:
```c
#include <stdckdint.h>

size_t bytes;
if (ckd_mul(&bytes, n, sizeof *p)) {
    return nullptr;          /* overflow */
}
int *p = malloc(bytes);
```
   `ckd_mul(&result, a, b)` returns `true` if the true result does not fit in `*result`. It also works for `ckd_add` and `ckd_sub`. GCC 14 and Clang 18 provide the header.
5. `malloc` memory is not zeroed. Reading it before you write is an error (undefined behavior for most types). Use `calloc` or `memset` when you need zeros.
6. Free each block exactly once. Pass `free` only a pointer that `malloc`, `calloc`, `realloc` or `aligned_alloc` returned (or `nullptr`). Never `free` a stack address, a string literal, or a pointer into the middle of a block.
7. After `free`, do not use the memory. Set the pointer to `nullptr` where it may be seen again.
- Source: https://en.cppreference.com/w/c/memory/malloc, https://en.cppreference.com/w/c/numeric/ckd_arithmetic (not fetched)


## 5. The safe `realloc` pattern
```c
int *grown = realloc(v->data, new_capacity * sizeof *v->data);
if (grown == nullptr) {
    return false;            /* v->data is still valid */
}
v->data = grown;
```
- The wrong form is `v->data = realloc(v->data, n);`. On failure it stores `nullptr` in `v->data` and the old block leaks.
- After a successful `realloc` every other pointer into the old block is dangling. This includes `&v->data[i]` that you saved. Keep an index, not a pointer, across a push.
- `realloc` copies the old bytes only when it moves the block. Expect the cost of a copy.
- Do not call `realloc(p, 0)`. In C23 it is undefined behavior.


## 6. A growable array: capacity, size and amortized growth
```c
typedef struct {
    int *data;
    size_t size;      /* elements in use */
    size_t capacity;  /* elements that fit */
} int_vector;
```
- `size <= capacity` is the invariant (a rule that is always true). Every function must keep it.
- Growth by a fixed amount makes `n` pushes cost O(n squared). Growth by a factor of 2 makes the average cost per push constant (amortized O(1)). The code in this module starts at 4 elements, then doubles.
- Test for the growth rule: in 1000 pushes the capacity changes at most about 9 times (4, 8, 16, ..., 1024). The test allows 12.
- `reserve(v, n)` makes room for `n` elements and never shrinks. It is useful when you know the final size.
- `shrink_to_fit` returns spare room. It sets the capacity to the size. For size 0, free the buffer and set `data` to `nullptr`.
- Doubling can overflow `size_t` for huge vectors. Use `ckd_mul(&wanted, v->capacity, 2)` and fail on overflow.
```c
bool int_vector_push(int_vector *v, int value)
{
    if (v->size == v->capacity) {
        size_t wanted = v->capacity == 0 ? 4 : v->capacity;
        if (v->capacity != 0 && ckd_mul(&wanted, v->capacity, (size_t)2)) {
            return false;
        }
        if (!int_vector_reserve(v, wanted)) {
            return false;
        }
    }
    v->data[v->size++] = value;
    return true;
}
```
- When a push fails, the vector must stay valid and unchanged. The test `test_reserve_overflow_keeps_vector` checks this.


## 7. Init and destroy: owning memory
- A type that owns heap memory needs a clear start state and a clear end. Here they are `int_vector_init` and `int_vector_destroy`.
- `init` sets `data = nullptr`, `size = 0`, `capacity = 0`. The empty vector owns nothing. `realloc(nullptr, n)` works as `malloc(n)`, so the first push needs no special case.
- `destroy` frees the buffer and resets the struct to the state `init` makes. A second `destroy` then calls `free(nullptr)`, which is safe.
- The caller that calls `init` must call `destroy`, on every path, including error paths.
- Do not copy an `int_vector` by assignment (`b = a`) and then destroy both. That is a double free. A copy that owns memory needs an explicit "clone" function.
- C23 empty initializer: `int_vector v = {};` gives a zeroed struct, which is a valid empty vector.
```c
int_vector v = {};
/* use v */
int_vector_destroy(&v);
```


## 8. Pop, get, set and bounds
- `get` and `set` in this module do not check the index. This is the same speed as an array. The caller must keep `index < v->size`.
- In a larger library you write a checked `at` that returns a pointer or `nullptr` (or an error code). A debug build can use `assert(index < v->size)`.
- `pop` removes the last element and gives it to an out parameter: `bool int_vector_pop(int_vector *v, int *out)`. The return value says if an element existed.
- `[[nodiscard]]` on a function that returns `bool` for failure makes the compiler warn when the caller ignores the result.
- Source: https://en.cppreference.com/w/c/language/attributes/nodiscard


## 9. Typical memory bugs
| Bug | Example | Effect |
|-----|---------|--------|
| Leak | `p = malloc(n); p = nullptr;` | The block is lost. The process grows. |
| Use after free | `free(p); *p = 1;` | Undefined. Can corrupt other data. |
| Double free | `free(p); free(p);` | Undefined. glibc often aborts with "free(): double free detected". |
| Invalid free | `free(&local)` or `free(p + 1)` | Undefined. |
| Heap overflow | `p = malloc(4); p[4] = 0;` | Writes past the block. |
| Underflow | `p[-1] = 0;` | Damages the allocator data. |
| Uninitialized read | `int *p = malloc(4); use(*p);` | Indeterminate value. |
| Size overflow | `malloc(n * sizeof *p)` with a huge `n` | Wrapped size, later overflow. |
| Wrong size | `malloc(sizeof p)` for `int *p` | Allocates the pointer size, not the object size. |
| Lost on failure | `p = realloc(p, n)` | Leak when `realloc` fails. |
| Dangling after realloc | Saved `&v->data[0]`, then push | The saved pointer points to freed memory. |
| Return of a local | `return &local;` | Dangling pointer. |
- Many of these give no error in a normal run. They show up as a random crash later. Always test under the tools in section 11.


## 10. Ownership rules that prevent most bugs
- Every block has one owner. The owner frees it. State this in the comment or name of the function ("returns a heap string that the caller must free").
- A function that borrows a pointer does not free it and does not keep it after it returns.
- A function that transfers ownership says so in its name or documentation.
- Free in the reverse order of allocation. Release what you hold on every error path. A common C style is a single cleanup label:
```c
int run(void)
{
    int rc = -1;
    int_vector a = {};
    char *text = nullptr;

    if (!int_vector_reserve(&a, 100)) {
        goto done;
    }
    text = malloc(256);
    if (text == nullptr) {
        goto done;
    }
    rc = 0;
done:
    free(text);
    int_vector_destroy(&a);
    return rc;
}
```
- Another way is an arena: allocate many small objects from one big block and free the block at once. See "Going further".


## 11. Finding memory bugs: tools
- Compiler warnings: `-Wall -Wextra` find simple faults. GCC `-fanalyzer` finds leaks and double free along paths in C code.
- AddressSanitizer (ASan): `gcc -fsanitize=address -fno-omit-frame-pointer -g`. It finds heap, stack and global overflow, use after free, double free and invalid free. On Linux it also reports leaks at exit (`ASAN_OPTIONS=detect_leaks=1`, on by default on Linux). It slows a program by about 2 times. Use `-O1` or `-O0` with `-g` for readable traces.
- UndefinedBehaviorSanitizer (UBSan): `-fsanitize=undefined` finds signed overflow, bad shifts, null dereference, misaligned access. Combine: `-fsanitize=address,undefined`.
- Valgrind: no recompile needed, but compile with `-g`. About 20 to 50 times slower.
```bash
valgrind --leak-check=full --show-leak-kinds=all --error-exitcode=1 ./test_vector
```
  Read: `definitely lost` is a real leak. `All heap blocks were freed -- no leaks are possible` is the clean result. `Invalid write of size 4` shows the line and the block that was freed or overrun.
- Do not run Valgrind and ASan in the same process. Use one tool at a time.
- glibc has debugging variables: `MALLOC_PERTURB_=165` fills new and freed memory with a pattern so that stale reads show up. `MALLOC_CHECK_=3` checks some heap faults.
- Source: https://clang.llvm.org/docs/AddressSanitizer.html (checked), https://valgrind.org/docs/manual/mc-manual.html (not fetched), https://gcc.gnu.org/onlinedocs/gcc/Static-Analyzer-Options.html (not fetched)


## 12. Zeroing and copying memory
- `memset(p, c, n)` sets `n` bytes to `c`. `memcpy(dst, src, n)` copies. The ranges must not overlap. `memmove` allows overlap. `memcmp(a, b, n)` compares bytes.
- A compiler can remove a `memset` on a buffer that you never read again. To wipe a secret, use `memset_explicit(p, 0, n)` (C23, `<string.h>`). It is not removed.
- Passing `nullptr` to `memcpy` or `memset` is undefined even when `n` is 0 (C23 as in older C). Guard the call when a pointer can be null.
- Source: https://en.cppreference.com/w/c/string/byte/memset (not fetched)


## 13. Alignment and `aligned_alloc`
- Memory from `malloc` is aligned for every type up to `max_align_t` (usually 16 bytes on x86-64).
- Use `aligned_alloc(64, size)` for cache line or SIMD needs. `size` must be a multiple of the alignment.
- Free with `free` (or `free_aligned_sized` in C23).
- `alignof(type)` gives the alignment of a type. In C23 `alignof` and `alignas` are keywords.
- Source: https://en.cppreference.com/w/c/memory/aligned_alloc (not fetched)


## 14. Stack memory, VLAs and `alloca`
- The stack is fast and automatic. Its size is limited. Deep recursion or large arrays crash with a segmentation fault (stack overflow).
- A variable length array `int a[n];` allocates on the stack. If `n` comes from input, an attacker can crash the program. Avoid VLAs for sizes you do not control. Some compilers can warn with `-Wvla`.
- `alloca` is not standard C. Do not use it.
- `ulimit -s` shows the stack limit in KiB.


## 15. What the operating system does (short)
- `malloc` takes memory from the heap through `brk`/`sbrk` or `mmap` system calls. `free` usually returns it to the allocator, not to the system.
- On Linux the kernel can give you more virtual memory than there is RAM (overcommit). `malloc` rarely returns `nullptr` for normal sizes. The process can be killed later by the out-of-memory killer. You must still check for `nullptr`: a huge request, a limit set by `ulimit -v`, or a different OS can fail.
- `errno` is set to `ENOMEM` when `malloc` fails on POSIX systems.
- A leak in a short program is freed when the process ends, but a leak in a server grows without limit.


## 16. Flexible array members (short)
A struct can end with an array without a size. The block holds the header and the array together:
```c
struct buffer {
    size_t length;
    char bytes[];
};

struct buffer *b = malloc(sizeof *b + 100);
```
- `sizeof *b` does not include `bytes`. You add the size of the array.
- The struct cannot be copied by assignment in a useful way and cannot be put in an array.
- Source: https://en.cppreference.com/w/c/language/struct


## Coming from another language
- Java, Python, JavaScript: a garbage collector frees memory when no reference remains. C has none. You free each block yourself.
- In those languages the standard list type grows for you. `int_vector` is the C version of that type, with the work visible.
- In those languages a failed allocation throws an error. In C it returns `nullptr`. Check each call.


## Project tasks
1. `int_vector_init` (`TODO(1)`). Set the three fields to the empty state. Hint: use `*v = (int_vector){...}`. Tests: `test_init` starts from garbage and checks the three fields.
2. `int_vector_reserve` (`TODO(2)`). Grow to at least `capacity` elements. Hints: return `true` early if big enough; use `ckd_mul` for the byte count; use the safe `realloc` pattern. Tests: `test_reserve` (pointer unchanged when the request is smaller), `test_reserve_overflow_keeps_vector` (huge request fails and the vector keeps its data).
3. `int_vector_push` (`TODO(3)`). Append, growing from 4 and then doubling. Hints: call `int_vector_reserve`; use `ckd_mul` for the doubling. Tests: `test_push_1000` pushes 1000 numbers and reads them back; `test_growth_is_geometric` counts capacity changes.
4. `int_vector_pop` (`TODO(4)`). Remove the last element, return it through `out`. Hint: `out` can be `nullptr`. Tests: `test_pop`.
5. `int_vector_shrink_to_fit` (`TODO(5)`). Set capacity to size; free the buffer at size 0. Tests: `test_shrink`.
6. `int_vector_destroy` (`TODO(6)`). Free and reset. Hint: reuse `init`. Tests: every test calls it; `test_destroy_twice` calls it two times; the sanitizer and Valgrind runs find leaks.


## Run the tests
```bash
cd solution
make test      # expect: 2055 passed, 0 failed
make asan      # same result, no sanitizer report
make valgrind  # same result, "All heap blocks were freed"
```
In `project/`, `make test` fails until you finish the tasks (`2 passed, 11 failed`).


## Common mistakes
- You write `v->data = realloc(v->data, n);` and leak the block when it fails.
- You keep a pointer to an element across a `push` and use it after the vector grew.
- You forget to multiply by `sizeof *v->data` and allocate bytes instead of elements.
- You call `destroy` and then use the vector.
- You copy a struct that owns memory and free it twice.
- You use `malloc` memory without writing it first.
- You ignore the return value of `push`.


## Going further
- Write a generic vector that stores elements of any size (`element_size` in the struct, `memcpy` for each element).
- Write a simple arena allocator: one `malloc` block and a bump pointer, with `arena_alloc` and `arena_reset`.
- Add `insert` and `erase` at an index with `memmove`. Test the shift.
- Add a custom failing allocator (a global counter that makes the n-th `malloc` return `nullptr`) and test that every error path frees all memory.


## Verification status
Run on 2026-12-14 with GCC 14.2.0, Valgrind (Debian, glibc 2.41):
- `cd solution && make test`: `2055 passed, 0 failed`; no warnings with `-std=c23 -Wall -Wextra -Wpedantic`.
- `cd solution && make asan`: `2055 passed, 0 failed`; no sanitizer report.
- `cd solution && make valgrind`: `2055 passed, 0 failed`; `All heap blocks were freed -- no leaks are possible`; `ERROR SUMMARY: 0 errors`.
- `cd solution && ./demo`: prints `0 1 4 9 ... 81` and `size=10 capacity=16`.
- `cd project && make test`: builds; tests fail as designed (`2 passed, 11 failed`).
- `diff -r solution/tests project/tests`: identical.
- NOT RUN: Clang build of this module, GCC 15. NOT CHECKED: `free_sized` in the local glibc 2.41 (the code does not use it).
- Statements about Valgrind speed (20 to 50 times), `MALLOC_PERTURB_`, `MALLOC_CHECK_`, `proc maps`, `aligned_alloc` size rule, and the memset/memcpy null rule come from my knowledge and are NOT checked against the sources.


## Sources
Checked with WebFetch on 2026-12-14:
- https://en.cppreference.com/w/c/memory/realloc: C23 `realloc(p, 0)` is undefined; failure keeps the old block; null pointer acts like `malloc`.
- https://en.cppreference.com/w/c/memory/malloc: alignment, failure return, `malloc(0)` is implementation-defined, thread safety.
- https://en.cppreference.com/w/c/memory/free_sized: `free_sized(void *ptr, size_t size)`, C23, `<stdlib.h>`.
- https://clang.llvm.org/docs/AddressSanitizer.html: what ASan finds, flags, `detect_leaks`, about 2x slowdown.
- https://gcc.gnu.org/projects/c-status.html: `stdckdint.h` is in GCC 14.
- https://en.cppreference.com/w/c/23: `memset_explicit`, `stdckdint.h` as C23 features.
Listed, not fetched:
- https://en.cppreference.com/w/c/language/storage_duration
- https://en.cppreference.com/w/c/memory/aligned_alloc
- https://en.cppreference.com/w/c/numeric/ckd_arithmetic
- https://en.cppreference.com/w/c/string/byte/memset
- https://en.cppreference.com/w/c/language/struct
- https://en.cppreference.com/w/c/language/attributes/nodiscard
- https://valgrind.org/docs/manual/mc-manual.html
- https://gcc.gnu.org/onlinedocs/gcc/Static-Analyzer-Options.html
- https://man7.org/linux/man-pages/man5/proc_pid_maps.5.html
My own design: the `int_vector` API, the growth rule (start 4, double), the tests.

Content without a source is the author's own design.
