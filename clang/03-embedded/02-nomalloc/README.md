# Programming Without malloc: Static Memory, Ring Buffers, and Pool Allocators in C23

> **Level:** Intermediate · **Time:** 4-5 hours · **Tested with:** ISO C23 (`-std=c23`), GCC 14.2

## What you will build

You build two data structures that need no heap. The first is a ring buffer, which is a fixed queue of bytes. The second is a memory pool, which is a fixed set of equal blocks. Both give O(1) allocate and free operations, where O(1) means constant time.

A test program checks the ring buffer and the pool. It checks wrap-around, full and empty states, pool exhaustion, alignment, reuse, and rejection of a pointer that does not belong to the pool.

## What you will learn

- Explain the four storage durations of C and where each kind of object lives in memory.
- Design a data structure with a fixed capacity and a clear error result.
- Implement a ring buffer with a power-of-two size and a mask.
- Implement a free-list pool allocator with a union.
- Align memory with `alignas` and check alignment with `alignof`.
- Measure stack use with `-fstack-usage` and warn about variable-length arrays.

## Before you start

### Prerequisites (skills)

- You can write a C function that takes a pointer and changes the object that it points to.
- You know the difference between a stack variable and a `malloc` allocation.
- You can read and write a `struct` and a `union` declaration.
- You can run `gcc` and `make`.

### Setup

1. You need `gcc` 14 or newer (or `clang` 19 or newer) and `make`.
2. Go to the module folder and run these commands.

```
cd project
make test      # builds and runs the tests; they fail until you finish the tasks
make           # builds the demo ./nomalloc_demo
make asan      # runs the tests with AddressSanitizer and UBSan
make clean
```

3. The finished code is in `solution/`. Use the same commands there.

## 1. Why firmware avoids the heap

Each section ends with a Source line. "Checked" means the fact was read in that source or run with GCC 14.2.

1. `malloc` can fail at run time. On a device with 16 KiB of RAM, a failure is a normal event and not a rare one. Code that cannot fail is easier to prove correct.
2. The time of `malloc` and `free` is not bounded. A real-time task must finish in a known time.
3. A heap can fragment: free memory exists, but not in one piece. The program cannot allocate a large block after hours of use.
4. A heap needs library code, a "break" or region from the linker, and often a lock. Small targets have none of these.
5. Safety standards (for example MISRA C and DO-178C practice) forbid or restrict dynamic allocation after start-up.
6. The rule that follows: decide every maximum size at design time. Put each object in static memory, on the stack, or in a pool. Return an error when a limit is reached. Do not crash.

Source: general design practice. MISRA C:2012 rule 21.3 forbids `malloc` and `free` (NOT fetched; paid standard). Section 7 of this module gives the technique.

## 2. The four storage durations

1. Automatic: the object exists from the entry of its block to the exit. Function parameters and block-scope variables without `static` are automatic. They normally live on the stack.
2. Static: the object exists for the whole run of the program. Objects at file scope and block-scope objects declared `static` have it. The program initializes them once, before `main`.
3. Thread: the object exists for the life of one thread (`thread_local`, a keyword in C23).
4. Allocated: the object comes from `malloc` and ends with `free`. This module does not use it.
5. A static object without an initializer is zero-initialized (numbers 0, pointers null). An initializer for a static object must be a constant expression. This is a rule from the C standard. The cppreference page does not state it.
6. Linkage: a file-scope `static` name or `constexpr` name (C23) has internal linkage (visible in one file). A file-scope name without `static` has external linkage (visible in the whole program). Use `static` for every name that other files do not need.

```c
static uint8_t rx_storage[256];     // static duration, zero-initialized, in .bss
static const char banner[] = "v1";  // static duration, usually in read-only memory
int counter;                        // external linkage, zero-initialized

void f(void)
{
    static int calls;               // static duration, internal state of f
    uint8_t scratch[32];            // automatic duration, on the stack
    calls++;
    (void)scratch;
}
```

7. A `static` local keeps its value between calls. It makes the function non-reentrant and not thread-safe. Prefer a state structure that the caller passes in.

Source: https://en.cppreference.com/w/c/language/storage_duration (checked: four durations, once-before-main for static objects, linkage rules, `constexpr` has internal linkage, `thread_local` in C23; zero initialization was NOT on that page and comes from the C standard, ISO/IEC 9899:2024 section 6.7.10, NOT fetched).

## 3. Where objects go in an executable

1. `.text`: machine code. `.rodata`: constants and string literals. `.data`: static objects with a non-zero initial value. `.bss`: static objects that start at zero (the file stores only the size).
2. On a microcontroller, `.text` and `.rodata` live in flash. `.data` lives in flash too, and a start-up routine copies it to RAM. `.bss` is zeroed by the start-up routine. You only need to know here that RAM use at link time is `.data` plus `.bss`, plus the stack.
3. Use `size` and `nm --size-sort` to see the numbers.

```
$ size nomalloc_demo
   text    data     bss     dec     hex filename
```

4. `const` on a file-scope object lets the compiler place it in `.rodata`. This saves RAM on a microcontroller. A `const` local is still on the stack.
5. The stack grows while functions call each other. Its size is fixed at link time on a microcontroller. A stack overflow writes into other data and gives no error message.

Source: https://en.cppreference.com/w/c/language/storage_duration (checked: durations). Section names follow the ELF specification (Executable and Linkable Format, NOT fetched): https://refspecs.linuxfoundation.org/elf/elf.pdf .

## 4. The stack: measure it, do not guess

1. A variable-length array (VLA, `int a[n];` with `n` not constant) takes stack space that depends on run-time input. A large `n` overflows the stack with no check. Avoid VLAs in firmware and in code that reads untrusted sizes. C23 keeps variably modified types, but VLA objects remain optional in the standard.
2. `alloca` has the same problem and is not standard C.
3. GCC options: `-Wvla` warns on every VLA. `-Wframe-larger-than=N` warns when a frame is larger than N bytes. `-Wstack-usage=N` warns when a function may use more than N bytes. `-fstack-usage` writes a `.su` file with one line per function: location, name, bytes, and a qualifier `static`, `dynamic`, or `bounded`.
4. Run `gcc -c -fstack-usage file.c` and read `file.su`. A `dynamic` line means the frame size changes at run time (a VLA or `alloca`).
5. Recursion has no static bound. Avoid it in firmware, or limit the depth with a counter.
6. Large local arrays belong in static memory. Check that they are not used by two threads or by an interrupt at the same time.

```c
void f(int n)
{
    int vla[n];          // -Wvla warns; -fstack-usage reports "dynamic"
    vla[0] = n;
}
```

Verified output (GCC 14.2): `arena_alloc 16 static`, `f 64 dynamic`, `main 320 static`.

7. A "stack watermark" test fills the stack with a known pattern (for example `0xA5`) at start-up. Later, count how many bytes still hold the pattern. The result is the unused stack.

Source: https://gcc.gnu.org/onlinedocs/gcc/Developer-Options.html (checked: `-fstack-usage`, `.su` file format and the qualifiers; `-Wstack-usage` and `-Wframe-larger-than` were NOT on that page and were checked by running GCC 14.2: `-Wvla` printed "ISO C90 forbids variable length array").

## 5. Alignment and padding

1. Every object type has an alignment: the object address must be a multiple of it. Misaligned access is slow on x86 and a fault on many microcontrollers.
2. `alignof(T)` gives the alignment of a type. `alignas(N)` sets a stricter alignment for an object or a member. In C23 both are keywords. `<stdalign.h>` is only needed for C17 and older code. `_Alignas` and `_Alignof` are the old spellings.
3. `max_align_t` (in `<stddef.h>`) has an alignment at least as strict as any scalar type. `malloc` returns memory that fits it. A pool that hands out blocks as "like malloc" must align each block to `alignof(max_align_t)`.
4. `alignas` is not allowed on bit-fields, on `register` objects, on function parameters, or in a `typedef`. Use it on an object or a struct or union member.
5. The compiler adds padding to the members of a `struct` so that each member is aligned. `sizeof(struct)` includes it. Put the largest members first to reduce padding. Use `offsetof(struct s, m)` (from `<stddef.h>`) to see the layout. Do not use a packed struct unless a protocol needs it.
6. A pointer to a misaligned address is undefined behavior (the standard does not define the result, so any result is allowed) as soon as you convert it, even if you never read it.

```c
struct sample {
    alignas(16) float v[4];   // each struct sample is 16-byte aligned
    uint8_t flags;
};
static_assert(alignof(struct sample) == 16);
static_assert(offsetof(struct sample, flags) == 16);
```

7. A union is as large as its largest member and has the strictest alignment of its members. This is why the pool block in this module is a union of a pointer and a byte array.

Source: https://en.cppreference.com/w/c/language/_Alignas (checked: `alignas` and `alignof` as C23 keywords, strictest-specifier rule, restrictions, `max_align_t` in `<stddef.h>`). Struct padding behavior was checked with `offsetof` and `static_assert` in GCC 14.2.

## 6. Ring buffers (circular queues)

1. A ring buffer is an array with a read index (`head`) and a write index (`tail`). Both wrap to 0 at the end of the array. It is a first-in first-out (FIFO) queue with a fixed capacity.
2. Empty: `head == tail`. Full: `(tail + 1) % N == head`. This design wastes one slot. It needs no extra count, and each index has only one writer.
3. Choose `N` as a power of two. Then `% N` equals `& (N - 1)`. The mask is one instruction. `stdc_has_single_bit(N)` from `<stdbit.h>` checks the rule at compile time.
4. `count = (tail - head) & mask`. Unsigned subtraction wraps, so no `if` is needed. Use unsigned types only. With a signed type this is undefined behavior on overflow.
5. Variant with free-running indices: let `head` and `tail` count up forever and use `index & mask` to address the array. Then `count = tail - head`, full is `count == N`, and no slot is lost. The indices must be unsigned, and `N` must divide 2^32 (a power of two).
6. Use a push function that returns `bool` and mark it `[[nodiscard]]`. A lost byte then needs a conscious decision: drop the new byte or drop the oldest.
7. Producer and consumer in two contexts (a main loop and an interrupt): when exactly one context writes `tail` and exactly one context writes `head`, the queue needs no lock. The indices must be `volatile` or atomic, and the stores must be in the right order. In this module you use one context only.
8. Do not copy the buffer when the queue wraps. Copy in two parts with `memcpy` if you need a bulk read.

```c
constexpr size_t RINGBUF_SIZE = 64;
static_assert(stdc_has_single_bit(RINGBUF_SIZE), "RINGBUF_SIZE must be a power of two");
constexpr size_t RINGBUF_MASK = RINGBUF_SIZE - 1;

bool ringbuf_push(ringbuf_t *rb, uint8_t byte)
{
    size_t next = (rb->tail + 1) & RINGBUF_MASK;
    if (next == rb->head)
        return false;
    rb->data[rb->tail] = byte;
    rb->tail = next;
    return true;
}
```

9. Test the wrap: push and pop more bytes than the capacity in several rounds. Most ring-buffer bugs appear only after the first wrap.

Source: the algorithm is standard practice. `stdc_has_single_bit` and `static_assert` without limits were checked with GCC 14.2 (see Verification status). https://en.cppreference.com/w/c/numeric/bit_manip (checked: `stdc_has_single_bit`).

## 7. Pool allocators

1. A pool holds `COUNT` blocks of one size. A free list links the free blocks. Allocate pops the first free block. Free pushes the block back. Both take O(1) time, and there is no external fragmentation.
2. The union trick: a free block does not hold user data, so its first bytes can hold the "next" pointer. A block is a `union` of `next` and a byte array. No extra memory is used.
3. Align the byte array with `alignas(max_align_t)` so that every block is aligned as `malloc` would align it.
4. After the free list is built, the order of the blocks is the order of the array. After you free a block, it becomes the first block in the list. The next allocation returns it again (last in, first out). Tests can use this.
5. Return `nullptr` when the pool is empty. The caller must check. Mark the function `[[nodiscard]]`.
6. Validate in `free`: the pointer must be inside the array and at the start of a block. Reject `nullptr`, a pointer to a stack variable, and a pointer into the middle of a block. Return `false` in this case. Compare addresses through `uintptr_t`, because comparing pointers into different objects with `<` is not defined by the standard.
7. Double free is the hard case: the same block goes on the list two times, and two later allocations return the same block. Detect it in a debug build by scanning the free list (O(n), linear time in the number of blocks), or keep a bitmap of allocated blocks.
8. Use a pool per object type. A pool of `struct message` blocks is safer than a general byte pool. Size the block with `sizeof(struct message)` and add a `static_assert(sizeof(struct message) <= POOL_BLOCK_SIZE)`.
9. Report the high-water mark (the smallest count of free blocks ever seen). It tells you how to size the pool.
10. Index-based pools: store small indices (`uint8_t`) instead of pointers. This saves RAM on a 64-bit host. It also works across processes that map the pool at different addresses.

```c
typedef union free_block {
    union free_block *next;
    alignas(max_align_t) uint8_t data[POOL_BLOCK_SIZE];
} free_block_t;

bool mempool_free(mempool_t *pool, void *ptr)
{
    if (!ptr)
        return false;
    uintptr_t base = (uintptr_t)&pool->blocks[0];
    uintptr_t addr = (uintptr_t)ptr;
    if (addr < base || addr >= base + sizeof pool->blocks)
        return false;
    if ((addr - base) % sizeof(free_block_t) != 0)
        return false;
    free_block_t *block = ptr;
    block->next = pool->free_list;
    pool->free_list = block;
    return true;
}
```

11. Strict aliasing: the pool writes a pointer into memory that the user also used as bytes of another type. This is allowed here because the object that the code accesses is the union member. If the caller keeps a pointer to the freed block and reads it, that is a use-after-free bug in the caller.

Source: the technique is standard (for example the "free list" in embedded real-time operating system (RTOS) memory pools; NOT cited from a document). Alignment facts: https://en.cppreference.com/w/c/language/_Alignas (checked). Integer-to-pointer conversion and `uintptr_t` rules: https://en.cppreference.com/w/c/types/integer (checked: `uintptr_t` can hold a `void *`).

## 8. Bump (arena) allocator: the third pool style

1. An arena has a byte array and a `used` offset. Allocate adds to `used` after it rounds up for alignment. You cannot free one object. You reset the whole arena at once.
2. It suits "per-frame" or "per-request" memory. Parse a message, use the objects, and then reset.
3. Always round the start address up to the requested alignment. Check for overflow before you change `used`.

```c
struct arena { alignas(max_align_t) uint8_t mem[256]; size_t used; };

void *arena_alloc(struct arena *a, size_t n, size_t align)
{
    uintptr_t base = (uintptr_t)a->mem;
    uintptr_t p = (base + a->used + align - 1) & ~(uintptr_t)(align - 1);
    if (p + n > base + sizeof a->mem)
        return nullptr;
    a->used = p + n - base;
    return (void *)p;
}
```

4. `align` must be a power of two. Reject other values.

Source: the snippet was compiled and run with GCC 14.2 (it printed `1 1`). The technique is standard practice (NOT cited).

## 9. C23 features used in this module

1. `constexpr size_t N = 64;` replaces `#define N 64` and `enum { N = 64 };`. It has a type and a scope. It works in `static_assert` and as an array size.
2. `nullptr` replaces `NULL`. `bool`, `true`, and `false` are keywords.
3. `[[nodiscard]]` on a function: the compiler warns when the caller ignores the result. Cast to `(void)` to ignore on purpose.
4. `[[maybe_unused]]` silences an unused-object warning (a starter file uses it).
5. `static_assert(cond)` needs no message.
6. `memset_explicit` (C23, `<string.h>`) clears memory so that the compiler cannot remove the write. Use it to wipe keys and passwords. glibc 2.41 does not declare it yet (GCC 14.2 reported an implicit declaration), so check `__STDC_VERSION_STRING_H__` or your library version first. A portable fallback is a `volatile` function pointer to `memset`.
7. `typeof` and `auto` type inference exist in C23, but this module does not need them.

Source: https://en.cppreference.com/w/c/string/byte/memset (checked: `memset_explicit` is C23 and prevents the removal). The missing declaration in glibc 2.41 was checked by compiling. `nullptr`, `constexpr`, and `[[nodiscard]]` were compile-checked with GCC 14.2.

## 10. Testing a fixed-capacity structure

1. Test the boundaries: capacity minus 1, capacity, and capacity plus 1.
2. Test the empty case on every read function.
3. Test wrap-around with more than one round.
4. Test that a failed push or alloc changes nothing. The count stays the same.
5. Test that returned pointers are distinct and aligned.
6. Run the tests with AddressSanitizer and UndefinedBehaviorSanitizer (UBSan) with `make asan`. They find an off-by-one error in the array index and a misaligned access.
7. Write the test as a small program with a `CHECK` macro. The macro counts passes and failures, and the program returns a non-zero exit code on failure. `make test` uses this.

Source: practice. `-fsanitize=address,undefined` ran clean on the solution (see Verification status).

## Coming from another language

- Java: `new` calls the garbage-collected heap. A C pool is similar to an object pool that you write yourself, with no collector and no growth.
- Python: lists grow without limit. A ring buffer has a fixed size, and you must decide what happens when it is full.
- Rust: `heapless` and `arrayvec` crates give the same fixed-capacity containers.

## Project tasks

1. **Ring buffer (TODO(1)).** Goal: implement `ringbuf_init`, `ringbuf_push`, `ringbuf_pop`, `ringbuf_count`, `ringbuf_full`, and `ringbuf_empty` in `ringbuf.c` with the mask. Hint: one slot stays unused. Tests: empty and full states, byte order, a full buffer rejects a push, and five rounds of wrap-around.
2. **Pool core (TODO(2)).** Goal: implement `mempool_init`, `mempool_alloc`, the normal path of `mempool_free`, and `mempool_available` in `mempool.c`. Hint: link `blocks[i].next` to `&blocks[i + 1]`. Tests: 16 blocks at the start, 16 distinct aligned pointers, all blocks free again after the free calls, and the last freed block is the next one that you allocate.
3. **Exhaustion (TODO(3)).** Goal: return `nullptr` from `mempool_alloc` when no block is free. Tests: the 17th allocation returns `nullptr`, and `mempool_available` is 0.
4. **Foreign pointers (TODO(4)).** Goal: make `mempool_free` return `false` for `nullptr`, for the address of a stack variable, and for a pointer into the middle of a block. Tests: those three calls return `false`, and the free count does not change.
5. **Compile-time check (TODO(5)).** Goal: add a `static_assert` in `ringbuf.c` that `RINGBUF_SIZE` is a power of two. Tests: none run it. Change `RINGBUF_SIZE` to 60 and see that the build fails. Then change it back.

## Run the tests

```
cd solution && make test
```

Expected result for `solution/`: `863 passed, 0 failed`. The unchanged starter in `project/` gives `27 passed, 836 failed` and a non-zero exit code.

## Common mistakes

- Use `% N` with a size that is not a power of two together with `& mask`. The mask only works for powers of two.
- Use a signed type for the indices. Wrap-around of a signed type is undefined.
- Return `block` and not `block->data` from `mempool_alloc`. Both have the same address here, but the code then depends on that fact.
- Free a block twice. The list then contains a cycle.
- Forget to check `nullptr` after `mempool_alloc`.
- Declare a large array as a local variable on a small target.

## Going further

- Add double-free detection to `mempool_free` with a scan of the free list. Enable it with a macro in debug builds.
- Change the ring buffer to free-running indices and make full mean `count == N`. Update the tests.
- Add a function `ringbuf_write(rb, data, len)` that copies in at most two `memcpy` calls.
- Add the bump allocator from section 8 with a `reset` function and tests for alignment.

## Verification status

Run on 2026-12-14 with GCC 14.2.0 (Debian, glibc 2.41):

- `solution/`: `make test` gave `863 passed, 0 failed`. `make asan` gave `863 passed, 0 failed`. `make` and `./nomalloc_demo` ran and printed the pool counts 16, 14, 16.
- `project/`: `make` builds with 0 warnings. `make test` gave `27 passed, 836 failed`, exit code 2.
- The arena and VLA snippets ran with GCC 14.2 (`-fstack-usage` output quoted in the stack section).
- clang 19: NOT RUN for this module.

## Sources

- https://en.cppreference.com/w/c/language/storage_duration : storage durations, linkage, `thread_local`, and static initialization (checked, with the note on zero initialization).
- https://en.cppreference.com/w/c/language/_Alignas : `alignas`, `alignof`, `max_align_t`, and restrictions (checked).
- https://gcc.gnu.org/onlinedocs/gcc/Developer-Options.html : `-fstack-usage` and the `.su` format (checked).
- https://en.cppreference.com/w/c/string/byte/memset : `memset_explicit` (checked).
- https://en.cppreference.com/w/c/numeric/bit_manip : `stdc_has_single_bit` (checked).
- https://en.cppreference.com/w/c/types/integer : `uintptr_t` (checked).
- https://refspecs.linuxfoundation.org/elf/elf.pdf : ELF section names (NOT fetched).
- Not checked against a source: the heap-avoidance reasons in the first section, the ring-buffer and pool designs (standard practice), and the MISRA rule number. The MISRA C:2012 rule 21.3 and the ISO/IEC 9899:2024 section 6.7.10 citations are NOT fetched.

Content without a source is the author's own design.
