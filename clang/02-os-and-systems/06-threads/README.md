# Threads with POSIX pthreads: mutexes, condition variables and a thread pool
> **Level:** Advanced · **Time:** 6-8 hours · **Tested with:** ISO C23 with POSIX.1-2008 threads (`pthread`); GCC 14.2.0, Clang 19.1.7, glibc 2.41, Linux 6.12

## What you will build
You build a thread pool (`thpool`). It has a fixed number of worker threads that take tasks from a bounded queue.

You write these parts:
- the worker loop,
- the creation,
- a non-blocking and a blocking submit,
- a wait that returns when all work is done,
- the safe shutdown.

A small program (`thdemo`) uses the pool to add up squares in parallel.

The tests check ordering, parallel running, a full queue, shutdown with queued work, tasks that submit tasks, and thousands of tasks. You also run them under ThreadSanitizer.

## What you will learn
- Create and join threads, and pass data to them without lifetime bugs.
- Explain a data race and fix it with a mutex or an atomic variable.
- Use a condition variable in the correct pattern (a predicate in a `while` loop).
- Build a bounded queue shared by many threads with one mutex and several condition variables.
- Shut down a pool so that no task is lost and no thread is left running.
- Avoid deadlock with a fixed lock order and short critical sections.
- Find races with ThreadSanitizer.

## Before you start
### Prerequisites (skills)
- You can write C functions with pointers, structs, function pointers and dynamic memory (`malloc`, `calloc`, `free`).
- You can check return values and `errno`.
- You can compile with `gcc -std=c23 -Wall -Wextra -Wpedantic` and read a Makefile.
- Recap: a function pointer has a type such as `void (*)(void *)`. You can store it in a struct and call it with `f(arg)`.
- A `void *` can hold the address of any object. You cast it back to the real type.

### Setup
1. Check that you have GCC 13 or newer (or Clang 18), GNU Make, and a Linux system.
2. Go to the project folder and build the program:
```bash
cd project            # or: cd solution
make                  # builds ./thdemo
```
3. Run the tests and the other checks:
```bash
make test             # builds and runs tests/test_thpool.c
make asan             # tests with AddressSanitizer + UBSan
make tsan             # tests with ThreadSanitizer
make clean
```
4. Try the program:
```bash
./thdemo 4 1000       # Sum of squares below 1000 = 332833500 (1000 tasks done by 4 threads)
```
The Makefile passes `-pthread` to the compiler and the linker.

## 1. Threads and processes
- A thread is a flow of control inside a process.
- All threads of a process share the address space (code, globals, heap) and the open files.
- Each thread has its own stack, its own registers and its own `errno`.
- Making a thread is cheaper than making a process. Sharing is easy, and that is also the danger: two threads can change the same variable at the same time.
- On Linux, each thread is a kernel task. `ps -L -p PID` lists them.
- The program stops only when `main` returns, or when any thread calls `exit`. The other threads then stop too.
- C11 added `<threads.h>` (`thrd_create`, `mtx_lock`, `cnd_wait`). glibc has it since 2.28.
- POSIX threads (`pthread_*`) are more common and have more features. They include barriers, read-write locks and robust mutexes.
- This module uses pthreads.

## 2. Create and join
- `int pthread_create(pthread_t *thread, const pthread_attr_t *attr, void *(*start)(void *), void *arg)` starts a thread.
- It returns `0` or an error number. It does not set `errno`.
- The thread function takes one `void *` and returns one `void *`.
- `pthread_join(thread, &result)` waits for the thread and gets its return value.
- Every thread that you do not detach must be joined once. If you do not, its resources stay, like a zombie process.
- `pthread_detach(thread)` says that nobody will join it. It cleans up by itself at the end.
```c
#include <pthread.h>

static void *work(void *arg)
{
    int n = *(int *)arg;
    printf("worker got %d\n", n);
    return nullptr;
}

int main(void)
{
    int value = 7;
    pthread_t thread;
    int rc = pthread_create(&thread, nullptr, work, &value);
    if (rc != 0) {
        fprintf(stderr, "pthread_create: %s\n", strerror(rc));
        return 1;
    }
    pthread_join(thread, nullptr);
    return 0;
}
```
- Compile and link with `-pthread`.
- On glibc 2.34 and newer, the library is part of libc. But `-pthread` is still the portable flag.

## 3. Lifetime of data that you pass to a thread
- The argument must stay valid until the thread has used it. A pointer to a local variable of a function that returns is a bug.
- A classic error: `pthread_create(&t, nullptr, work, &i)` in a loop. All threads then see the same `i`, and `i` changes.
- Give each thread its own object. Use an array element or a `malloc`ed struct.
```c
int ids[4];
pthread_t threads[4];
for (int i = 0; i < 4; i++) {
    ids[i] = i;
    pthread_create(&threads[i], nullptr, work, &ids[i]);
}
for (int i = 0; i < 4; i++) {
    pthread_join(threads[i], nullptr);   /* ids lives until here */
}
```
- Do not return a pointer to a local variable from the thread function.
- Return a heap object, or write the result into a struct that the caller owns.

## 4. Data races
- A data race happens when two threads access the same memory location at the same time.
- At least one access is a write, and nothing orders the accesses. In C this is undefined behavior.
- Typical result: `counter++` in two threads loses updates, because `++` is three steps (read, add, write).
- The compiler and the processor reorder and cache memory accesses.
- A loop `while (!done) {}` can read `done` once and spin forever. `volatile` does not fix races between threads.
- Fixes: a mutex around the access, an atomic variable, or no sharing. With no sharing, each thread has its own data, and you join the results.
```c
#include <stdatomic.h>
static atomic_int counter;
/* in each thread: */
atomic_fetch_add(&counter, 1);
```

## 5. Mutexes
- A mutex (mutual exclusion lock) lets one thread at a time run a piece of code. That piece is the critical section.
- Static initialization: `pthread_mutex_t lock = PTHREAD_MUTEX_INITIALIZER;`.
- Dynamic initialization: `pthread_mutex_init(&lock, nullptr)`, and `pthread_mutex_destroy(&lock)` when you are done.
- `pthread_mutex_lock` waits until the lock is free. `pthread_mutex_unlock` releases it.
- `pthread_mutex_trylock` returns `EBUSY` at once if the lock is taken.
- Only the thread that locked a mutex may unlock it.
- Unlock a mutex that you did not lock, or lock it twice in one thread, and the result is undefined. Use `PTHREAD_MUTEX_ERRORCHECK` in tests to find such bugs.
- Keep critical sections short. Do not do I/O, `sleep` or run user code while you hold a lock, unless you must.
- Guard each shared variable with one mutex, and write down which one.
```c
pthread_mutex_lock(&g->lock);
g->value += 1;
pthread_mutex_unlock(&g->lock);
```
- Always unlock on every path, including early `return`. In C there is no automatic unlock. A single exit point per function helps.

## 6. Condition variables
- A mutex lets threads take turns. A condition variable lets a thread sleep until another thread says "something changed".
- `pthread_cond_wait(&cond, &lock)` does three things as one step. It releases the mutex, it sleeps, and when it wakes, it locks the mutex again. You must hold the mutex when you call it.
- `pthread_cond_signal(&cond)` wakes one waiter. `pthread_cond_broadcast(&cond)` wakes all.
- Rules:
  1. Always wait in a `while` loop that checks the real condition (the predicate). A wait can return without a signal (spurious wake-up). Another thread may also have taken what you waited for.
  2. Change the predicate while you hold the mutex.
  3. Signal after the change. You may signal with or without the lock held. Holding it is simpler to reason about.
```c
pthread_mutex_lock(&q->lock);
while (q->count == 0 && !q->stopping) {
    pthread_cond_wait(&q->not_empty, &q->lock);
}
/* here the lock is held and the condition is true (or we are stopping) */
pthread_mutex_unlock(&q->lock);
```
- A `signal` that no thread waits for is lost. That is why the predicate lives in a variable. A thread that comes later sees the variable, and it does not wait.
- One condition variable can serve one predicate. This pool uses three:
  - `not_empty`: workers wait for a task.
  - `not_full`: a blocking submit waits for room.
  - `idle`: a `wait` call waits for all work to end.

## 7. The bounded queue
- A thread pool is a bounded queue plus workers.
- The queue is a ring: an array, a `head` index, and a `count`. The next free place is `(head + count) % capacity`.
```c
task *queue;        /* calloc(capacity, sizeof *queue) */
size_t capacity, head, count;

/* push (lock held, count < capacity) */
queue[(head + count) % capacity] = next;
count++;

/* pop (lock held, count > 0) */
task next = queue[head];
head = (head + 1) % capacity;
count--;
```
- A bounded queue gives back-pressure. When producers are faster than workers, the queue fills up. Then the producers must slow down or fail.
- An unbounded queue grows until memory is gone.
- There are two choices for a full queue. A non-blocking submit fails with `EAGAIN`, and the caller decides. A blocking submit waits on `not_full` until a worker takes a task. Offer both.
- Never drop a task silently. A full queue must give an error or a wait.

## 8. The worker loop
- Each worker repeats these steps:
  1. Lock.
  2. Wait while the queue is empty and the pool is not stopping.
  3. If the queue is empty and the pool is stopping, leave.
  4. Take a task. Unlock.
  5. Run the task. Lock.
  6. Update the counters.
- The task runs without the lock. If it ran with the lock, only one task could run at a time. A task that submits another task would then deadlock.
- The worker leaves only when the queue is empty. So a shutdown does not lose queued work.
- Count the running tasks (`active`) and the finished tasks (`completed`) under the same mutex. When `count == 0 && active == 0`, broadcast `idle`.
```c
static void *worker(void *arg)
{
    thpool *pool = arg;
    pthread_mutex_lock(&pool->lock);
    for (;;) {
        while (pool->count == 0 && !pool->stopping) {
            pthread_cond_wait(&pool->not_empty, &pool->lock);
        }
        if (pool->count == 0) {
            pthread_mutex_unlock(&pool->lock);
            return nullptr;
        }
        task next = pool->queue[pool->head];
        pool->head = (pool->head + 1) % pool->capacity;
        pool->count--;
        pool->active++;
        pthread_cond_signal(&pool->not_full);
        pthread_mutex_unlock(&pool->lock);

        next.func(next.arg);

        pthread_mutex_lock(&pool->lock);
        pool->active--;
        pool->completed++;
        if (pool->count == 0 && pool->active == 0) {
            pthread_cond_broadcast(&pool->idle);
        }
    }
}
```

## 9. Create the pool, and failure
- Allocate the pool, the thread array and the queue. If one allocation fails, free the others and return `nullptr`.
- Initialize the mutex and the condition variables before you start any thread. A worker uses them at once.
- `pthread_create` can fail. The error `EAGAIN` means the system has no more threads.
- If thread number 3 of 8 fails, stop and join the 2 that run. Then free everything, set `errno`, and return `nullptr`.
- Keep a count of the threads that really started.
- Return an error for impossible arguments (zero threads, zero capacity) with `EINVAL`.

## 10. Submit, wait, destroy
- Submit:
  1. Lock.
  2. For the blocking version, wait while the queue is full and the pool is not stopping.
  3. If the pool is stopping, fail with `ECANCELED`.
  4. If the queue is full, fail with `EAGAIN`.
  5. Store the task. Do `count++`.
  6. Signal `not_empty`. Unlock.
- Wait: lock. Run `while (count > 0 || active > 0) pthread_cond_wait(&idle, &lock)`. Unlock.
- A task that submits another task keeps `active` above zero until it ends. So `wait` does not return too early.
- Destroy: lock. Set `stopping`. Broadcast `not_empty` and `not_full`. Unlock. Join every worker. Destroy the mutex and the condition variables. Free the memory.
- Rules for destroy:
  - No other thread may use the pool after destroy starts.
  - Never call destroy from a worker thread, because a thread cannot join itself.
  - Stop submitting before you destroy.
```c
static void stop_and_join(thpool *pool)
{
    pthread_mutex_lock(&pool->lock);
    pool->stopping = true;
    pthread_cond_broadcast(&pool->not_empty);
    pthread_cond_broadcast(&pool->not_full);
    pthread_mutex_unlock(&pool->lock);
    for (size_t i = 0; i < pool->thread_count; i++) {
        pthread_join(pool->threads[i], nullptr);
    }
}
```

## 11. Deadlock
- A deadlock is a state in which threads wait for each other forever.
- Four conditions must hold: exclusive locks, hold and wait, no preemption, and circular wait.
- The common case: thread A holds lock 1 and wants lock 2. Thread B holds lock 2 and wants lock 1.
- Fix: a global lock order. Every thread takes lock 1 before lock 2.
- For two locks of the same kind, order them by address. Lock the one with the lower address first.
- Other fixes:
  - Hold only one lock at a time.
  - Use `pthread_mutex_trylock` and back off.
  - Do not call unknown code (callbacks) while you hold a lock.
- A task that waits for the pool inside the pool (`thpool_wait` called from a task) deadlocks. Its own `active` count never reaches zero. Do not do this.
- A pool with one thread, and tasks that wait for each other's results, also deadlocks. Tasks in a pool should not block on other tasks of the same pool.

## 12. Atomics versus mutexes
- An atomic variable is good for one counter, one flag, or a pointer swap.
- A mutex is for several variables that must change together.
- `atomic_fetch_add`, `atomic_load`, `atomic_store` and `atomic_compare_exchange_strong` use sequentially consistent order by default. That is the safe choice.
- Do not build your own locks from atomics unless you must. Lock-free structures are hard to get right.

## 13. Thread-safe and thread-local
- A function is thread-safe if two threads can call it at the same time.
- Not safe: `strtok` (use `strtok_r`), `rand` (use `rand_r` or a per-thread generator), `localtime` (use `localtime_r`), `strerror` in older systems (use `strerror_r`), and `getenv` with `setenv` at the same time.
- `errno` is per thread.
- The standard I/O functions (`printf`) lock a stream. So single calls do not mix their bytes, but two calls can interleave.
- Thread-local storage: each thread has its own copy of a variable.
- C23 has the keyword `thread_local`. C11 had `_Thread_local`. GCC also has `__thread`.
```c
static thread_local int tasks_run;     /* one counter per thread, no lock needed */
```
- `pthread_once(&once, init)` (or `call_once` from `<threads.h>`) runs an initializer exactly once, even when many threads call it.

## 14. Other pthread tools
- Read-write lock: `pthread_rwlock_t`. Many readers, or one writer. Use it only when reads are much more frequent than writes, and when the reads take some time.
- Barrier: `pthread_barrier_t`. `pthread_barrier_wait` blocks until N threads arrive. It is good for phases of a parallel algorithm.
- Spin lock: `pthread_spin_lock`. Use it only for very short critical sections with no blocking.
- Thread attributes: stack size (`pthread_attr_setstacksize`) and detach state. The default stack of a thread is 8 MB of address space on Linux.
- Cancellation (`pthread_cancel`) is hard to use right. Prefer a `stopping` flag that the thread checks.

## 15. How many threads
- For work that uses the processor, use about as many threads as there are processors (`sysconf(_SC_NPROCESSORS_ONLN)`). More threads only add switching cost.
- For work that waits (network, disk), use more threads, or use an event loop instead.
- Lock contention can make a program slower with more threads. Measure it.
- False sharing: two threads that write two variables on the same cache line (64 bytes) slow each other down. Put hot counters on separate lines (`alignas(64)`). Or give each thread its own counter, and add them at the end.

## 16. Threads, `fork` and signals
- After `fork` in a threaded program, the child has only the calling thread.
- Locks that other threads held stay locked in the child. Between `fork` and `exec`, call only async-signal-safe functions. Prefer `posix_spawn`.
- A signal sent to a process goes to any one thread that does not block it.
- A common design: block all signals in the main thread before you create other threads. Then give one thread the job to call `sigwait` and react.
- A handler must not lock a mutex. If the interrupted thread holds that mutex, the program deadlocks.

## 17. Find bugs: ThreadSanitizer, Helgrind, gdb
- ThreadSanitizer: `gcc -fsanitize=thread -g`. It reports data races with the two stack traces. It slows the program by 5 to 15 times. Do not mix it with AddressSanitizer in one build.
- Helgrind: `valgrind --tool=helgrind ./prog`. It is slower. It finds lock-order problems and misuse of the API.
- gdb: `info threads` and `thread apply all bt` show where each thread is. A hung program often has all threads in `pthread_cond_wait` or `pthread_mutex_lock`.
- A test that can hang must have a timeout. The tests of this module use `alarm`.
- A race that disappears when you add `printf` is still a race. Fix it. Do not hide it.

## Coming from another language
- Java: `Thread`, `synchronized`, `ExecutorService` (a thread pool), `BlockingQueue`. Python: `threading` (the GIL limits parallel Python code), `concurrent.futures.ThreadPoolExecutor`. Go: goroutines and channels. JavaScript: worker threads.
- Those pools use the same design: a queue, worker threads, a mutex, and condition variables inside. In C, you write the locking yourself, and you decide the memory rules.

## Project tasks
1. `worker` (`TODO(1)`). Goal: the loop that each worker thread runs. Hints: follow the steps in the comment. Run the task without the lock. Stop only when the queue is empty and the pool is stopping. Tests: every task runs (2000 tasks). A single worker keeps the order of tasks. Shutdown runs queued tasks.
2. `thpool_create` (`TODO(2)`). Goal: allocate the pool, start the threads, and handle errors. Hints: `calloc`. `EINVAL` for zero arguments. Count started threads. Clean up when `pthread_create` fails. Tests: zero threads or zero capacity gives `nullptr` with `EINVAL`. 50 create-and-destroy rounds. Four tasks that wait for each other run at the same time (4 threads really run in parallel).
3. `submit` (`TODO(3)`). Goal: the shared function for `thpool_submit` and `thpool_submit_wait`. Hints: `block` selects the wait on `not_full`. Errors: `EINVAL`, `ECANCELED`, `EAGAIN`. Tests: a `nullptr` function gives `EINVAL`. A full queue gives `EAGAIN` at once. A blocking submit stays blocked while the queue is full, and returns `0` when a worker takes a task. 5000 tasks with a mutex-protected counter give the exact sum.
4. `thpool_wait` (`TODO(4)`). Goal: wait until the queue is empty and no task runs. Hints: `while` loop on `idle`. Tests: the counter is exact after the wait. A task that submits a new task (a chain of 6) is fully done when `wait` returns.
5. `stop_and_join` (`TODO(5)`). Goal: stop the workers and join them. Hints: set the flag under the lock. Broadcast both `not_empty` and `not_full`. Join the threads that really started. Tests: 100 queued tasks all run before `thpool_destroy` returns. No thread is left (ASan and TSan runs end clean).
6. Explore (no `TODO`). Run `./thdemo 1 100000`, then `./thdemo 8 100000`, and compare the time (`time ./thdemo ...`). Add a `sleep` of 10 ms to the task, and compare again. Run `make tsan`. Remove the lock in `add_square` in `main.c`, and read the ThreadSanitizer report.

## Run the tests
```bash
cd solution
make test      # expect: 7459 passed, 0 failed  (and thdemo prints the sum 332833500)
make asan      # expect: 7459 passed, 0 failed
make tsan      # expect: 7459 passed, 0 failed and no ThreadSanitizer warning
```
In `project/`, the tests fail until you finish the tasks (`2 passed, 12 failed`). The test program stops by itself after 120 seconds (`alarm`) if your code hangs.

## Common mistakes
- You wait on a condition variable with `if` and not `while`.
- You change the predicate without the mutex, and a wake-up is lost.
- You run the task while you hold the pool lock, and the pool runs one task at a time.
- You pass the address of a loop variable to `pthread_create`.
- You forget to join the threads, or you join a thread two times.
- You forget `broadcast` in the shutdown, and a thread that sleeps on `not_full` never wakes.
- You free the pool while a worker still uses it.
- You drop a task silently when the queue is full.
- You call `thpool_wait` or `thpool_destroy` from inside a task.

## Going further
- Add `thpool_submit_with_result` that returns a "future". A future is a small struct with a mutex, a condition variable and a result. Add a function to wait for it.
- Add a `thpool_shutdown_now` that drops queued tasks and returns how many it dropped.
- Add per-thread task counts with `thread_local`, and print them at the end of `thdemo`.
- Replace the single queue with one queue per worker plus work stealing, and measure the speed.

## Verification status
Run on 2026-12-15 with GCC 14.2.0, Clang 19.1.7, glibc 2.41, Linux 6.12 (Debian 13), 8 processors:
- `cd solution && make test`: `7459 passed, 0 failed`. `thdemo 4 1000` printed the sum `332833500`. No warnings with `-std=c23 -Wall -Wextra -Wpedantic`. Run 5 times: the same result each time.
- `cd solution && make asan`: `7459 passed, 0 failed`. No sanitizer report.
- `cd solution && make tsan` (`-fsanitize=thread`): `7459 passed, 0 failed`. No ThreadSanitizer warning.
- `valgrind -q --error-exitcode=9 ./test_thpool` on the solution: no report, exit code 0.
- `clang -std=c23 -Wall -Wextra -Wpedantic -pthread -c` on the solution sources: no warnings.
- `cd project && make test`: builds with no warnings. Tests fail as designed (`2 passed, 12 failed`).
- `diff -r solution/tests project/tests`: identical.
- NOT RUN: Helgrind, ARM or other weak-memory processors, macOS or BSD, a non-glibc C library (musl), `<threads.h>`, `pthread_rwlock_t`, barriers, `thread_local` and `pthread_once` code (described only), a failing `pthread_create` (the error path was reviewed, not run).
- NOT CHECKED against a source: the default thread stack size on every system, that `strtok`, `strerror`, `rand` and `localtime` are the full list of non-thread-safe functions, the `ECANCELED` choice (my own design).

## Sources
Sources listed, not re-read for this module. Facts in the theory come from my own knowledge and from the behavior of the tests on glibc 2.41 and Linux 6.12.
- https://man7.org/linux/man-pages/man7/pthreads.7.html (listed, not re-read: overview, thread-safe functions; sections 1 and 13)
- https://man7.org/linux/man-pages/man3/pthread_create.3.html and https://man7.org/linux/man-pages/man3/pthread_join.3.html (listed, not re-read: sections 2 and 9)
- https://man7.org/linux/man-pages/man3/pthread_mutex_lock.3p.html and https://man7.org/linux/man-pages/man3/pthread_cond_wait.3p.html (listed, not re-read: mutex rules, spurious wake-ups; sections 5 and 6)
- https://pubs.opengroup.org/onlinepubs/9699919799/ (listed, not re-read: POSIX.1-2008, including the thread chapters)
- https://en.cppreference.com/w/c/thread (listed, not re-read: C11 `<threads.h>`; section 1)
- https://en.cppreference.com/w/c/atomic (listed, not re-read: atomics; sections 4 and 12)
- https://en.cppreference.com/w/c/23 (listed, not re-read: C23 `nullptr`, `thread_local`, `[[nodiscard]]`, `constexpr`)
- https://clang.llvm.org/docs/ThreadSanitizer.html (listed, not re-read: ThreadSanitizer; section 17)
- https://valgrind.org/docs/manual/hg-manual.html (listed, not re-read: Helgrind; section 17)

Content without a source is the author's own design. The `thpool` API, the three condition variables, and the test set are the author's own design.
