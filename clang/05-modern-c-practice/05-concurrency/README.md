# Concurrency in C: Threads, Atomics, and the Memory Model

> **Level:** Advanced · **Time:** 6-8 hours · **Tested with:** ISO C23; POSIX threads (POSIX.1-2008); gcc 14.2 and clang 19 with ThreadSanitizer; glibc 2.41

## What you will build

You build five pieces of concurrent code on Linux:

- a lock-free ring buffer for one producer and one consumer (SPSC),
- a shared counter, first made safe with a mutex, then with an atomic variable,
- a lazy one-time initialization,
- a per-thread counter,
- a bounded blocking queue that uses a mutex and condition variables,
- a small thread pool on top of that queue.

The tests run under ThreadSanitizer (TSan). TSan reports a data race as a failure.

## What you will learn

- State the standard definition of a data race, and explain why it is undefined behavior (UB).
- Protect shared data with a mutex, and wait with a condition variable.
- Use atomic operations, and choose a memory order (relaxed, acquire, release, seq_cst).
- Build a lock-free single-producer, single-consumer queue.
- Use `thread_local`, `pthread_once`, and `call_once` correctly.
- Find races with ThreadSanitizer, and read its report.

## Before you start

Prerequisites (skills):

- You can write C with pointers, `struct` types, and function pointers.
- You can allocate memory with `malloc`, and free it with `free`.
- You know what a process and a thread are, at a basic level.
- You can read a `Makefile` with the targets `all`, `test`, `asan`, and `clean`.

Setup:

1. Install the tools. You need `gcc` 14 or `clang` 19, `make`, and a Linux system with the ThreadSanitizer runtime (`libtsan`).
2. Run these commands in the `solution` folder or the `project` folder.

```sh
cd solution          # or: cd project
make test            # builds with -fsanitize=thread and runs the 8 tests
make asan            # AddressSanitizer + UBSan build of the same tests
make clean
cd ../demo
make run             # C11 <threads.h> demo (not built with TSan, see section 13)
```

3. To use another compiler, run `make test CC=clang`.

## 1. Concurrency, threads, and shared memory

A thread is a flow of control inside a process. All threads of a process share the same memory. Shared memory is fast. It is also the source of the worst bugs in C. Examples are a data race, a deadlock, and a lost wake-up.

C11 added a memory model, `<stdatomic.h>`, and `<threads.h>`. C23 keeps them. Support is optional. A compiler that defines `__STDC_NO_ATOMICS__` or `__STDC_NO_THREADS__` does not provide the header. Source: https://en.cppreference.com/w/c/thread

Two sets of APIs are in use:

| API | Where | Notes |
|---|---|---|
| POSIX threads (`<pthread.h>`) | Linux, macOS, BSD | Most complete. This module uses it for all tested code. |
| C11 threads (`<threads.h>`) | glibc 2.28 and newer, musl, some others | Small subset of pthreads. Not on macOS, and not on older MSVC. |
| Windows threads | Windows | Different API. |

## 2. The memory model: the data race

The C standard defines the behavior of threads in 5.1.2.4 ("Multi-threaded executions and data races"). Key terms:

- **Conflicting actions**: two memory accesses to the same memory location, where at least one access is a write.
- **Happens before**: a partial order on actions. If A happens before B, the effects of A are visible to B. Within one thread, "sequenced before" gives this order. Between threads, "synchronizes with" gives this order.
- **Data race**: the program has two conflicting actions in different threads. At least one action is not atomic. Neither action happens before the other.
- **A data race is UB.** The result is not "a wrong number". The compiler can assume that no race exists, and it can optimize on that basis.

Source for the memory-order terms: https://en.cppreference.com/w/c/atomic/memory_order (the page uses these terms, but it gives no formal text. The formal text is in 5.1.2.4 of the standard. NOT fetched here.)

A race on a plain `int`:

```c
int counter;                         /* shared */

void *work(void *arg)
{
    for (int i = 0; i < 100000; i++) {
        counter++;                   /* data race: read, add, write */
    }
    return arg;
}
```

Two threads can read the same value, and both can write back `value + 1`. One increment is lost. Worse, the compiler can keep `counter` in a register for the whole loop.

Facts:

- `volatile` does **not** fix a race. It does not make an access atomic, and it does not order accesses between threads.
- A race on a single `bool` flag, on a `double`, or on a struct is also UB.
- "It works on x86" is not a defense. The compiler and other CPUs change the result.

There are three ways to avoid a race:

1. Do not share. Give each thread its own data, for example with `thread_local`.
2. Protect each access with the same lock (a mutex).
3. Use atomic operations.

## 3. Threads with POSIX threads

```c
#define _POSIX_C_SOURCE 200809L
#include <pthread.h>
#include <stdio.h>

static void *hello(void *arg)
{
    printf("thread %d\n", *(int *)arg);
    return nullptr;
}

int main(void)
{
    pthread_t t;
    int id = 1;
    if (pthread_create(&t, nullptr, hello, &id) != 0) {
        return 1;
    }
    pthread_join(t, nullptr);
    return 0;
}
```

Rules:

- Compile and link with `-pthread` (gcc and clang). This flag sets the compile and link options.
- `pthread_create` returns 0 on success, or an error number. It does **not** set `errno`.
- The argument pointer must stay valid until the thread has used it. Passing `&id` of a local variable that goes out of scope before the thread runs is a bug. Pass the address of data that outlives the thread. Or pass an integer cast with `(void *)(uintptr_t)i`.
- Join every thread with `pthread_join`, or detach it with `pthread_detach`. A thread that you neither join nor detach leaks its resources.
- When the start routine returns, the thread ends. When `main` returns, the whole process ends, including the other threads.
- With `-std=c23`, you need `_POSIX_C_SOURCE 200809L` before any include, to see the POSIX declarations.

## 4. Mutexes

A mutex (mutual exclusion lock) lets one thread at a time run a critical section.

```c
static pthread_mutex_t lock = PTHREAD_MUTEX_INITIALIZER;
static unsigned long total;

void add_one(void)
{
    pthread_mutex_lock(&lock);
    total++;
    pthread_mutex_unlock(&lock);
}
```

Rules:

- Each shared variable has **one** mutex that guards it. Write that rule in a comment next to the variable.
- Lock before every read and every write of the variable. A read without the lock is a race.
- Keep the critical section short. Do not call unknown code, do not do I/O, and do not wait for another lock inside it, if you can avoid it.
- Always unlock on every path. One function with a `goto` exit label, or `[[gnu::cleanup]]`, helps.
- Do not lock the same normal mutex twice in one thread. It deadlocks. Use a recursive mutex only when the design needs one. Prefer to change the design.
- Destroy a mutex only when no thread uses it.
- In code that must be robust, check the return value of the lock calls. In the default mutex type, the lock calls fail only for programming errors.

**Deadlock**: two or more threads wait for each other's lock forever. The standard cure is a **lock order**. Every thread takes the locks in the same global order. A second rule: never call a user callback while you hold a lock.

## 5. Condition variables

A condition variable lets a thread sleep until another thread says that a condition might now be true. A condition variable always works with a mutex and with a predicate. A predicate is a test on shared data.

```c
pthread_mutex_lock(&q->lock);
while (q->count == 0 && !q->closed) {      /* loop: test the predicate again */
    pthread_cond_wait(&q->not_empty, &q->lock);
}
/* here the lock is held and the predicate is true */
pthread_mutex_unlock(&q->lock);
```

Rules:

1. Wait inside a `while` loop, not an `if`. A wait can return without a signal (a spurious wake-up). Another thread can also take the item first.
2. Change the predicate while you hold the mutex. Signal after you change it. You can signal while you hold the lock, or after you release it.
3. `pthread_cond_signal` wakes one thread. `pthread_cond_broadcast` wakes all threads. Use `broadcast` for events such as "closed" or "idle".
4. `pthread_cond_wait` unlocks the mutex while it waits. It locks the mutex again before it returns.
5. Do not wait without a predicate. A signal that arrives before the wait is lost.

## 6. Atomic operations (`<stdatomic.h>`)

An atomic operation is indivisible. No other thread sees a half-done result. Atomic objects have the type `_Atomic T`. Examples are `atomic_int` and `atomic_size_t`.

```c
#include <stdatomic.h>

atomic_ulong total = 0;                      /* initialized before threads start */

void add_one(void)
{
    atomic_fetch_add_explicit(&total, 1, memory_order_relaxed);
}
```

Main operations:

| Operation | Effect |
|---|---|
| `atomic_load`, `atomic_store` | read or write |
| `atomic_exchange` | write, and return the old value |
| `atomic_compare_exchange_strong` / `_weak` | if the value equals the expected value, write; else load the current value into expected |
| `atomic_fetch_add/sub/and/or/xor` | read-modify-write, and return the old value |
| `atomic_flag_test_and_set`, `atomic_flag_clear` | the one type that is always lock-free |
| `atomic_init` | initialize an atomic that is not yet shared |
| `atomic_thread_fence`, `atomic_signal_fence` | fences |

Each operation has an `_explicit` form with a `memory_order` argument. The plain form uses `memory_order_seq_cst`.

Facts:

- Operators work on `_Atomic` variables too: `x++`, `x += 1`, and `x = 5`. They use `seq_cst`. They are easy to miss in a code review, so many teams use the function forms.
- `atomic_is_lock_free(&x)` and the macros `ATOMIC_INT_LOCK_FREE` and so on tell whether an atomic type uses a lock inside. 0 means never. 1 means sometimes. 2 means always lock-free.
- An atomic access to a struct is allowed, but it can use a hidden lock.
- Initialize an atomic with `ATOMIC_VAR_INIT` (obsolete), with `atomic_init`, or with a plain initializer in the declaration: `atomic_int x = 0;`.

**Compare and exchange.** Use a loop:

```c
int old = atomic_load_explicit(&x, memory_order_relaxed);
int desired;
do {
    desired = old * 2;
} while (!atomic_compare_exchange_weak_explicit(
             &x, &old, desired,
             memory_order_acq_rel, memory_order_relaxed));
```

`_weak` can fail without a reason on some CPUs, so use it in a loop. `_strong` does not fail without a reason, so use it when you do not loop. On failure, `old` holds the current value.

**ABA problem:** a compare-exchange sees the same value `A`. But between your read and your write, the value changed to `B` and back to `A`. For lock-free stacks, this is a real bug. Fixes are version counters, hazard pointers, or no lock-free structures.

## 7. Memory orders

Each atomic operation has a memory order. The memory order tells the compiler and the CPU which other memory operations may move across the operation. Source: https://en.cppreference.com/w/c/atomic/memory_order

| Order | Use |
|---|---|
| `memory_order_relaxed` | Atomicity only. No ordering. Use it for counters and statistics. |
| `memory_order_acquire` | Load. Later operations of this thread stay after it. |
| `memory_order_release` | Store. Earlier operations of this thread stay before it. |
| `memory_order_acq_rel` | Read-modify-write: acquire and release. |
| `memory_order_seq_cst` | Acquire and release, plus one total order of all `seq_cst` operations. This is the default. |
| `memory_order_consume` | Load that orders dependent reads. Compilers treat it as acquire. Do not use it. |

**Release-acquire pairing** is the core pattern. If thread A stores with release, and thread B loads the same variable with acquire and reads the value that A wrote, then A's store synchronizes with B's load. Everything that A wrote before the store is visible to B after the load.

```c
int payload;                 /* plain data */
atomic_int ready = 0;

/* thread A */
payload = 42;
atomic_store_explicit(&ready, 1, memory_order_release);

/* thread B */
while (atomic_load_explicit(&ready, memory_order_acquire) == 0) {
}
/* payload == 42 here */
```

With `relaxed` on both sides, thread B can see `ready == 1` and a stale `payload`. That is a data race on `payload`, and TSan reports it. The module test showed this. When the `release` in the ring buffer `push` is changed to `relaxed`, TSan reports a data race in `test_spsc_two_threads`.

Guidelines:

1. Start with the default (`seq_cst`). It is the easiest order to reason about.
2. Weaken an order only on a hot path, only with a proof, and only with a test under TSan.
3. A relaxed operation never creates a "happens before" edge.
4. A lock (`pthread_mutex_lock` and `pthread_mutex_unlock`) gives acquire and release. You do not need atomics inside a locked region.

## 8. Lock-free SPSC ring buffer

A ring buffer has a fixed array, a `head` (the next slot to read), and a `tail` (the next slot to write). With one producer thread and one consumer thread, no lock is needed:

- Only the producer writes `tail`. Only the consumer writes `head`.
- The capacity is a power of two. So `index & mask` replaces `%`.
- `head` and `tail` only increase. Their difference is the count. Unsigned wrap-around keeps that true.

```c
bool spsc_push(spsc *q, uint32_t value)           /* producer thread only */
{
    size_t tail = atomic_load_explicit(&q->tail, memory_order_relaxed);
    size_t head = atomic_load_explicit(&q->head, memory_order_acquire);
    if (tail - head > q->mask) {
        return false;                              /* full */
    }
    q->slots[tail & q->mask] = value;
    atomic_store_explicit(&q->tail, tail + 1, memory_order_release);
    return true;
}

bool spsc_pop(spsc *q, uint32_t *out)              /* consumer thread only */
{
    size_t head = atomic_load_explicit(&q->head, memory_order_relaxed);
    size_t tail = atomic_load_explicit(&q->tail, memory_order_acquire);
    if (head == tail) {
        return false;                              /* empty */
    }
    *out = q->slots[head & q->mask];
    atomic_store_explicit(&q->head, head + 1, memory_order_release);
    return true;
}
```

Why this is correct:

- The producer writes the slot. Then it publishes the slot with a **release** store to `tail`. The consumer reads `tail` with **acquire**, so it sees the slot value.
- The consumer reads the slot. Then it frees the slot with a **release** store to `head`. The producer reads `head` with **acquire**, so it does not overwrite a slot that the consumer still reads.
- Each thread reads its own index with `relaxed`, because no other thread writes that index.

Details:

- Put `head` and `tail` on different cache lines (`alignas(64)`). This avoids false sharing. Two threads that write to the same cache line slow each other down, even when they use different variables.
- The queue is correct only for **one** producer and **one** consumer. With two producers, it breaks. For that case, use a mutex queue or a multi-producer design.
- The struct must be allocated with the alignment of its members: `aligned_alloc(64, sizeof *q)`. The size must be a multiple of the alignment. The `sizeof` of an `alignas(64)` struct is such a multiple.

## 9. Thread-local storage

A `thread_local` variable has one instance for each thread. In C23, `thread_local` is a keyword. In C11, it was a macro for `_Thread_local` in `<threads.h>`. Source: https://en.cppreference.com/w/c/thread

```c
unsigned tl_next(void)
{
    static thread_local unsigned n;
    return ++n;
}
```

- A thread-local variable with static duration starts at zero in each thread.
- It needs no lock.
- Typical uses are a per-thread error buffer, a random generator state, a cache, and `errno`. On POSIX, `errno` is thread-local.
- A pointer to a thread-local variable must not go to another thread after the first thread ends.

## 10. One-time initialization

`pthread_once` (and `call_once` in `<threads.h>`) run an initialization function exactly once. This is true even when many threads call the function at the same time. All callers wait until the initialization is complete.

```c
static pthread_once_t once = PTHREAD_ONCE_INIT;
static struct config cfg;

static void init(void) { cfg.value = 42; }

const struct config *config_get(void)
{
    pthread_once(&once, init);
    return &cfg;
}
```

Do not write "double-checked locking" with a plain `bool` flag. That pattern is a data race.

## 11. A bounded blocking queue

A bounded queue connects producer threads and consumer threads. It gives back-pressure: a producer waits when the queue is full.

Design (task 7):

- One mutex guards the buffer, the counters, and the `closed` flag.
- `not_empty` wakes the consumers. `not_full` wakes the producers.
- `bq_close` sets `closed`, and it calls `pthread_cond_broadcast` on both conditions.
- `bq_pop` returns the items that were pushed before the close. It returns `false` only when the queue is closed **and** empty.
- `bq_push` returns `false` when the queue is closed.

This design gives a clean shutdown. Close the queue, join the consumers, and free the queue.

## 12. A thread pool

A pool starts N worker threads once. It gives them tasks through a queue. This avoids the cost of one thread for each task.

Design (task 8):

- `pool_submit` counts the task as pending under the pool lock, then pushes the task. If the push fails, it undoes the count.
- A worker pops a task, runs it, and frees it. Then the worker decrements `pending` under the lock. When `pending` reaches 0, it broadcasts `idle`.
- `pool_wait` waits for `pending == 0` in a `while` loop.
- `pool_free` closes the queue and joins the workers. The workers drain the queue before they stop.

Count the task **before** you push it. If you count after the push, a fast worker can run the task and decrement `pending` first. Then `pending` underflows.

## 13. ThreadSanitizer

ThreadSanitizer (TSan) instruments each memory access. It tracks the happens-before relation at run time. It reports a data race with both stack traces.

```sh
cc -std=c23 -O1 -g -fsanitize=thread -pthread test.c -o test
TSAN_OPTIONS=halt_on_error=1 ./test
```

Facts:

- A report shows the kind of access (read or write), the thread, the code line, and the previous conflicting access.
- TSan finds only the races that **happen** in the run. A test must run the concurrent paths.
- TSan cannot be combined with AddressSanitizer in one binary. Run them in separate builds.
- TSan makes the program 5 to 15 times slower. It uses 5 to 10 times more memory.
- With `halt_on_error=1`, the process exits with a non-zero code at the first report. The test harness of this module runs each test in a child process. So a report marks only that test as failed.

**Known problem with C11 `<threads.h>` on this setup.** On the machine that this module used (glibc 2.41, gcc 14.2, clang 19.1.7), two checks showed these results:

1. A program that starts a thread with `thrd_create` under `-fsanitize=thread` crashes in TSan with a `SEGV` in the thread start. This happened with both gcc and clang.
2. A program that uses `mtx_lock` and `mtx_unlock` in threads that were started with `pthread_create` gets false data-race reports. TSan does not know the C11 mutex functions.

For this reason, all code under test uses POSIX threads. The `demo/` folder shows `<threads.h>` (`thrd_create`, `mtx_*`, `cnd_*`, `call_once`, `tss_*`), built **without** TSan. The facts above apply to this machine only. Newer compiler runtime versions can fix them. NOT checked on other systems.

Other tools: Helgrind (`valgrind --tool=helgrind`) and DRD find locking errors without a rebuild. This module did NOT run them.

## 14. C11 `<threads.h>` quick reference

Source: https://en.cppreference.com/w/c/thread

| Task | C11 | POSIX |
|---|---|---|
| Start a thread | `thrd_create(&t, fn, arg)`. `fn` returns `int`. | `pthread_create`. `fn` returns `void *`. |
| Wait for a thread | `thrd_join(t, &res)` | `pthread_join` |
| Mutex | `mtx_init(&m, mtx_plain)`, `mtx_lock`, `mtx_unlock`, `mtx_destroy` | `pthread_mutex_*` |
| Recursive mutex | `mtx_recursive` | `PTHREAD_MUTEX_RECURSIVE` |
| Condition variable | `cnd_init`, `cnd_wait`, `cnd_signal`, `cnd_broadcast` | `pthread_cond_*` |
| Once | `call_once(&flag, fn)` with `ONCE_FLAG_INIT` | `pthread_once` |
| Thread-specific data | `tss_create`, `tss_get`, `tss_set` | `pthread_key_*` |
| Thread-local variable | `thread_local` | the same keyword in C23 |

C11 threads return `thrd_success`, `thrd_error`, `thrd_nomem`, `thrd_timedout`, or `thrd_busy`. The C11 set has no thread priorities, no read-write lock, no barrier, and no thread names. Use it for portable, simple code. Use POSIX threads when you need more.

## 15. Common concurrency bugs

| Bug | Symptom | Cure |
|---|---|---|
| Data race | wrong numbers, rare crashes | lock, atomic, or no sharing |
| Deadlock | program hangs | one global lock order; no callbacks under a lock |
| Lost wake-up | thread sleeps forever | predicate loop; signal after the state change |
| Use after join or free | crash | clear ownership; join before free |
| Stack data passed to a thread | garbage values | pass heap or static data |
| False sharing | slow code, no wrong result | align hot variables to separate cache lines |
| Priority inversion | latency spikes | priority inheritance mutex (`PTHREAD_PRIO_INHERIT`) |
| Signal handler locks | deadlock | only async-signal-safe calls in a handler |

## 16. Design advice

1. Prefer message passing (queues) to shared mutable state.
2. Prefer one lock to many locks. Prefer a coarse lock to a clever lock-free design. Do this until measurement says otherwise.
3. Write down which thread owns each object, and which lock guards each shared variable.
4. Lock-free code needs a model of the memory orders. Write the proof in words next to the code. Test it under TSan with many iterations. Test it on at least two different CPUs. x86-64 is a strong memory model, and it hides mistakes. ARM does not.
5. Make functions thread-safe, or document that they are not.

## Coming from another language

- Java: `synchronized` and `volatile`, or `Interlocked`, have a defined memory model. C has its own memory model. In C, `volatile` has no thread meaning.
- Python: the global interpreter lock hides many races. C has no such lock.
- Go, Rust: channels and ownership give safe sharing. In C, you build the queue (section 11) and the rules yourself.

## Project tasks

Work in `project/`. Each task has a `TODO(n)` comment. All code compiles. The stubs return placeholders, so the tests fail until you finish.

1. **spsc_new and spsc_free** in `src/spsc.c`. Goal: allocate the struct (64-byte aligned) and the slot array. Reject a capacity that is not a power of two, or that is less than 2. Hint: `stdc_has_single_bit` from `<stdbit.h>`. Test: capacities 0, 1, and 6 give `nullptr`. Capacity 4 works.
2. **spsc_push and spsc_pop**. Goal: the lock-free algorithm of section 8. Hint: a relaxed load of your own index, an acquire load of the other index, and a release store after the slot access. Test: a single-thread fill and drain. Then 200000 values between two threads, in order, under TSan.
3. **counter_mutex_run** in `src/counter.c`. Goal: N threads add 1 each, `iters` times, under a `pthread_mutex_t`. Test: totals for 4 times 25000, 1 times 10, and 3 times 0.
4. **counter_atomic_run**. Goal: the same result, with `atomic_fetch_add_explicit` and `memory_order_relaxed`. Test: totals.
5. **config_get and config_init_count**. Goal: use `pthread_once`. The init function sets `value = 42` and counts its calls. Test: 8 threads, one init, and one shared pointer.
6. **tl_next**. Goal: a `thread_local` counter. Test: four threads each reach 1000. The main thread is not changed by them.
7. **bounded queue** in `src/pool.c` (`bq_*`). Goal: a mutex and two condition variables. Blocking push and pop. `bq_close`. Test: two producers and two consumers, 5000 items each, with an exact sum. Push and pop after close.
8. **thread pool** (`pool_*`). Goal: workers, `pool_submit`, `pool_wait`, and `pool_free`. Hint: count the task before the push. Test: 1000 tasks that add to an atomic, then 100 more after a wait. `pool_new(0, 4)` is `nullptr`.

## Run the tests

```sh
cd solution && make test
```

Expected result for `solution/`: `8 passed, 0 failed`. Expected result for `project/` at the start: `0 passed, 8 failed`. If a test hangs, a thread waits for a signal that never comes. Check your predicate loop and your `close` code.

## Common mistakes

- You use `if` instead of `while` around `pthread_cond_wait`.
- You read a shared variable without the lock, "because it is only a read".
- You use `volatile` to share data between threads.
- You use `memory_order_relaxed` for a flag that publishes other data.
- You count a task after you push it. A fast worker then makes `pending` negative, and the value wraps.
- You pass the address of a loop variable to `pthread_create`.
- You use the SPSC queue with two producers.
- You run TSan and AddressSanitizer in one binary.

## Going further

- Change `spsc` to carry `void *`. Measure the speed of relaxed against seq_cst with a timer.
- Add `pool_try_submit`, which does not block when the queue is full.
- Write a multi-producer queue with a mutex, and compare it to the SPSC queue.
- Run `valgrind --tool=helgrind` on the test binary built without TSan.

## Verification status

- `make test` in `solution/` with gcc 14.2.0 (`-fsanitize=thread -O1`, `TSAN_OPTIONS=halt_on_error=1`): `8 passed, 0 failed`, no compiler warnings. PASSED.
- `make test CC=clang` in `solution/` with clang 19.1.7: `8 passed, 0 failed`. PASSED.
- `make asan` in `solution/` with gcc 14.2.0: `8 passed, 0 failed`. PASSED.
- `make test` in `project/` with gcc 14.2.0: `0 passed, 8 failed`. As expected.
- Mutation check: in `solution/src/spsc.c`, the `release` store of `tail` was changed to `relaxed`. TSan reported `data race`, and `test_spsc_two_threads` failed. The file was then restored. Observed.
- `demo/`: `make run` with gcc and with clang prints `sum=21 init_calls=1 main_per_thread=0`. PASSED.
- `thrd_create` under `-fsanitize=thread` crashed with `SEGV` (gcc 14.2.0 and clang 19.1.7, glibc 2.41). `mtx_lock` with `pthread_create` threads gave false race reports. Observed on this machine only.
- NOT RUN: Helgrind and DRD, ARM or other weak-memory CPUs, macOS, Windows, and `-fsanitize=thread` with another libc.
- The formal wording of 5.1.2.4 and 7.17.3 is NOT quoted. The definitions here are paraphrased from the standard, as summarized on cppreference.

## Sources

- https://en.cppreference.com/w/c/atomic/memory_order (checked: the six `memory_order` values, release-acquire, `seq_cst`, and the message-passing example. The page defers the formal terms to the standard.)
- https://en.cppreference.com/w/c/thread (checked: the `<threads.h>` function list, `__STDC_NO_THREADS__`, `__STDC_NO_ATOMICS__`, and `thread_local` as a keyword in C23.)
- https://gcc.gnu.org/projects/c-status.html (named for the C23 status. Not used for a concurrency claim.)
- ISO/IEC 9899:2024 clause 5.1.2.4 (data race definition) and clause 7.17 (atomics): cited from memory of the C11 text. NOT fetched in this module.
- POSIX.1-2008 `pthread_*` functions: https://pubs.opengroup.org/onlinepubs/9699919799/ (named. NOT fetched.)
- ThreadSanitizer options and `halt_on_error`: https://github.com/google/sanitizers/wiki/ThreadSanitizerFlags (named. NOT fetched. The flag was run and works.)
- Content without a source is the author's own design. This includes the observations about TSan and `<threads.h>`, the mutation check, and the module design.
