# Shared memory on Linux and POSIX: mmap, shm_open and a lock-free ring buffer
> **Level:** Advanced · **Time:** 6-8 hours · **Tested with:** ISO C23 with POSIX.1-2008 and Linux extensions (`MAP_ANONYMOUS`); GCC 14.2.0, Clang 19.1.7, glibc 2.41, Linux 6.12

## What you will build
You build a library (`shmring`) and two programs (`producer` and `consumer`).

The library creates and opens named shared-memory regions and anonymous shared regions. It also has a ring buffer of small messages that lives inside a region. One process pushes messages, and another process pops them. No lock is needed.

The producer reads lines from standard input, and the consumer prints them. Tests run two real processes, send 20000 messages in order, and check the edge cases.

## What you will learn
- Map memory that two processes share, with `mmap`, with `shm_open` and with `MAP_ANONYMOUS`.
- Create, size, open and remove a named shared-memory object, and say who owns the cleanup.
- Explain why shared data needs synchronization, and why `volatile` is not enough.
- Use C11 atomics with acquire and release ordering to build a single-producer single-consumer ring buffer.
- Design a data layout that two processes can use: fixed-size types, no pointers, aligned fields.
- Explain what `SIGBUS` means for a mapping, and how to avoid it.
- Choose between spinning, sleeping and process-shared locks.

## Before you start
### Prerequisites (skills)
- You can write C functions with pointers, structs and arrays, and check return values and `errno`.
- You can write `fork` and `waitpid` code.
- Recap: `fork` makes a child process that has a copy of the memory of the parent. After `fork`, a write in one process is not seen in the other.
- You know what a file descriptor is.
- Recap: `open` and `shm_open` return a small integer. `close(fd)` releases it. `fstat(fd, &info)` gives the size in `info.st_size`.
- You can read a Makefile and compile with `gcc -std=c23 -Wall -Wextra -Wpedantic`.

### Setup
1. Check that you have GCC 13 or newer (or Clang 18), GNU Make, and a Linux system. The tests use `sh`, `seq`, `cmp` and `timeout`. They look at the folder `/dev/shm`.
2. Go to the project folder and build the programs:
```bash
cd project            # or: cd solution
make                  # builds ./producer and ./consumer
```
3. Run the tests and the other checks:
```bash
make test             # builds and runs tests/test_shmring.c and tests/run.sh
make asan             # same tests with AddressSanitizer + UBSan
make clean
```
4. Try the programs. Use two terminals:
```bash
# two terminals:
seq 1 5 | ./producer /my-ring      # terminal 1
./consumer /my-ring                # terminal 2 prints 1 to 5
ls /dev/shm                        # the region exists while the producer runs
```

## 1. Why shared memory
- A pipe or a socket copies each byte from the writer to the kernel, and from the kernel to the reader.
- Shared memory has no copy. Both processes use the same physical pages.
- It is the fastest way for two processes on one machine to share data.
- The price: the kernel gives you no help with timing. You must make sure that the reader does not read half-written data.
- Typical uses: a database buffer pool, a video frame, a cache that many worker processes read, or a fast message queue.

## 2. Virtual memory and pages
- Each process has virtual addresses. The kernel and the hardware map them to physical pages.
- A page has a fixed size, 4096 bytes on most systems.
- Two processes share memory when the mappings of both point to the same physical pages. The virtual addresses can be different.
- Because the addresses differ, a pointer that one process stores in shared memory is wrong in the other process. Store offsets or indexes, never pointers.
- `sysconf(_SC_PAGESIZE)` gives the page size. Mappings are in whole pages.
- An offset in `mmap` must be a multiple of the page size.

## 3. `mmap` and `munmap`
- Signature: `void *mmap(void *addr, size_t length, int prot, int flags, int fd, off_t offset)`.
- `prot` is `PROT_READ`, `PROT_WRITE`, `PROT_EXEC`, or `PROT_NONE`. A write to memory without `PROT_WRITE` gives `SIGSEGV`.
- `flags` must have `MAP_SHARED` or `MAP_PRIVATE`.
  - `MAP_SHARED`: writes are seen by every process that maps the same object. For a file, the writes also reach the file.
  - `MAP_PRIVATE`: copy-on-write. Writes stay in your process.
- `MAP_ANONYMOUS`: no file is behind the mapping. The memory starts as zeros. Use `fd = -1`.
- With `MAP_SHARED | MAP_ANONYMOUS`, a child made by `fork` shares the memory with its parent.
- On failure, `mmap` returns `MAP_FAILED`, which is `(void *)-1`, not `nullptr`. Always compare with `MAP_FAILED`.
- `munmap(addr, length)` removes the mapping. The data in the object stays.
```c
#include <sys/mman.h>

void *mem = mmap(nullptr, 4096, PROT_READ | PROT_WRITE, MAP_SHARED | MAP_ANONYMOUS, -1, 0);
if (mem == MAP_FAILED) {
    perror("mmap");
    return 1;
}
pid_t pid = fork();
if (pid == 0) {
    *(int *)mem = 42;       /* the parent sees this */
    _exit(0);
}
waitpid(pid, nullptr, 0);
printf("%d\n", *(int *)mem);   /* 42 */
munmap(mem, 4096);
```
- `MAP_ANONYMOUS` is not in POSIX.1-2008, but Linux, macOS and BSD have it.
- With `-std=c23` and `_GNU_SOURCE` (or `_DEFAULT_SOURCE`), it is visible on glibc.

## 4. Named shared memory: `shm_open`
- Two unrelated processes need a name to find the same memory. POSIX gives `shm_open`.
- The name starts with one `/` and has no other `/`.
- On Linux, the objects are files in `/dev/shm` (a memory file system, `tmpfs`).
- Four steps create and use a region:
  1. `shm_open(name, O_CREAT | O_EXCL | O_RDWR, 0600)` returns a descriptor. `O_EXCL` fails with `EEXIST` if the name is in use.
  2. `ftruncate(fd, size)` sets the size. A new object has size 0.
  3. `mmap(nullptr, size, PROT_READ | PROT_WRITE, MAP_SHARED, fd, 0)` maps it.
  4. `close(fd)`. The mapping stays valid.
- The other process calls `shm_open(name, O_RDWR, 0)` (no `O_CREAT`), then `mmap`.
```c
int fd = shm_open("/demo", O_CREAT | O_EXCL | O_RDWR, 0600);
if (fd == -1) {
    perror("shm_open");
    return 1;
}
if (ftruncate(fd, 4096) == -1) {
    perror("ftruncate");
    shm_unlink("/demo");
    return 1;
}
void *mem = mmap(nullptr, 4096, PROT_READ | PROT_WRITE, MAP_SHARED, fd, 0);
close(fd);
```
- On glibc before 2.34, you must link with `-lrt`. With glibc 2.34 and newer, and with this module's Makefile, it is not needed.
- Use mode `0600` (owner only), unless other users must share the region.

## 5. Size and `SIGBUS`
- If you map more bytes than the object has, the pages beyond the end have no data behind them.
- A read or a write there gives `SIGBUS` (bus error), not an error code.
- Another process can shrink the object (`ftruncate` to a smaller size). Then the processes that still use the removed pages get `SIGBUS`.
- Rule: when you open an existing region, call `fstat` and check that `info.st_size >= size`. Fail with `EINVAL` if not.
```c
struct stat info;
if (fstat(fd, &info) == -1 || (size_t)info.st_size < size) {
    close(fd);
    errno = EINVAL;
    return -1;
}
```
- There is a window of time. A consumer can open the object after the creator called `shm_open`, and before the creator called `ftruncate`. The size is then 0, and `fstat` shows it. The consumer can retry after a short sleep.

## 6. Lifetime and cleanup
- A shared-memory object lives until somebody calls `shm_unlink(name)` or the system restarts.
- It does not go away when the processes that use it end.
- `shm_unlink` removes the name. Mappings that already exist stay valid until `munmap` or process exit.
- The memory is freed when the last mapping is gone.
- Decide who unlinks. A simple rule: the creator unlinks, after the consumers are done.
- A program that crashes leaves the object behind. The next start then fails with `EEXIST` (because of `O_EXCL`).
- A common fix: call `shm_unlink(name)` before `shm_open(... O_EXCL ...)`. Do this only if you are sure that no other copy of your program runs.
- Look for leftovers with `ls -l /dev/shm`. Remove one by hand with `rm /dev/shm/name`.
- `/dev/shm` uses RAM. A large leftover wastes memory.
```c
int rc = munmap(addr, size);
if (name != nullptr) {
    shm_unlink(name);
}
```

## 7. File-backed mappings
- `mmap` can map a normal file. You `open` the file, then `mmap` it with `MAP_SHARED`.
- Reads and writes to the memory read and write the file. The kernel loads pages on demand.
- With `MAP_SHARED` and `PROT_WRITE`, changes reach the file at some time.
- `msync(addr, length, MS_SYNC)` forces it. `fsync` on the descriptor alone is not enough in all cases.
- Use it for large read-only files (an index, a model) and for simple persistent data.
- Do not use it for tiny files. `read` is simpler.
- If another process truncates the file while you read the mapping, you get `SIGBUS`.

## 8. Data races and why you need synchronization
- Two threads or processes use the same memory. At least one writes, and nothing orders the accesses. This is a data race.
- In C, a data race is undefined behavior. In practice you see torn values, old values and reordered writes.
- The compiler and the processor reorder reads and writes. On x86, the processor reorders little. On ARM, it reorders a lot. A program that works on x86 can break on ARM.
- `volatile` is not a fix. It stops the compiler from removing an access. But it does not make an access atomic, and it does not order other accesses.
- Use C11 atomics instead of `volatile` flags and `__sync_synchronize()`.
- A flag alone is not enough. "Write the data, then set the flag" needs the data write to be seen before the flag. Release and acquire give this.

## 9. C11 atomics in a nutshell
- Include `<stdatomic.h>`. Types: `atomic_int`, `atomic_size_t`, `atomic_bool`, or `_Atomic(T)`.
- `atomic_load_explicit(&x, order)` and `atomic_store_explicit(&x, value, order)`.
- Also `atomic_fetch_add`, `atomic_exchange`, `atomic_compare_exchange_strong` and more.
- Memory orders that you need here:
  - `memory_order_relaxed`: the access is atomic, with no ordering. Use it for a value that only one side writes and that same side reads.
  - `memory_order_release` (on a store): all writes before this store are visible to a thread that reads this value with acquire.
  - `memory_order_acquire` (on a load): all writes that the other side did before its release store are visible after this load.
  - `memory_order_seq_cst`: the default of `atomic_load` and `atomic_store`. It is the strongest and the simplest. Use it when unsure.
- Atomics in shared memory work between processes only if they are lock-free.
- Check `ATOMIC_LONG_LOCK_FREE == 2` (always lock-free). A non-lock-free atomic uses a hidden lock. That lock exists in each process separately.
- Put `static_assert(ATOMIC_LONG_LOCK_FREE == 2);` in your code. C23 allows `static_assert` without a message.
```c
atomic_store_explicit(&ready, 1, memory_order_release);     /* writer */
if (atomic_load_explicit(&ready, memory_order_acquire)) {   /* reader */
    /* the data that the writer wrote before the store is visible here */
}
```

## 10. Layout of shared data
- Both programs must agree on the layout. Put the struct in one header, and include it in both.
- Use fixed-width types (`uint32_t`, `uint64_t`) for fields that are saved or shared between different builds. `int` and `long` can differ.
- No pointers inside shared memory. Use indexes or offsets.
- Mind padding and alignment. `alignas(64)` puts a field on its own cache line (64 bytes on most processors).
- Two fields that different processors write often should be on different cache lines. If not, the processors fight for the line. They fight even though they do not touch the same bytes. This is false sharing. It can make a program many times slower.
```c
typedef struct {
    alignas(64) atomic_size_t head;   /* written by the consumer only */
    alignas(64) atomic_size_t tail;   /* written by the producer only */
    alignas(64) atomic_bool closed;
    ring_slot slots[RING_SLOTS];
} ring;
```
- Put a version number or a magic number in the first bytes if two different programs open the same region. The consumer checks it before it trusts the layout.

## 11. A single-producer single-consumer ring buffer
- A ring buffer is an array that you use in a circle.
- It has two counters: `tail` (next place to write) and `head` (next place to read). They only grow. The index is `counter % SLOTS`.
- Empty: `head == tail`. Full: `tail - head == SLOTS`.
- The subtraction works even when the counters wrap around, because it uses unsigned arithmetic.
- With exactly one producer and one consumer, you need no lock:
  - Only the producer writes `tail`. Only the consumer writes `head`.
  - The producer writes the slot, then stores `tail + 1` with release.
  - The consumer loads `tail` with acquire, reads the slot, then stores `head + 1` with release.
  - The producer reads `head` with acquire before it reuses a slot. So the consumer has finished with it.
- Each side reads its own counter with `relaxed`, because nobody else changes it.
```c
int ring_push(ring *r, const void *data, size_t length)
{
    if (length > RING_MSG_MAX) {
        errno = EMSGSIZE;
        return -1;
    }
    size_t tail = atomic_load_explicit(&r->tail, memory_order_relaxed);
    size_t head = atomic_load_explicit(&r->head, memory_order_acquire);
    if (tail - head == RING_SLOTS) {
        errno = EAGAIN;
        return -1;
    }
    ring_slot *slot = &r->slots[tail % RING_SLOTS];
    slot->length = (uint32_t)length;
    memcpy(slot->data, data, length);
    atomic_store_explicit(&r->tail, tail + 1, memory_order_release);
    return 0;
}
```
- With more than one producer or more than one consumer, this design is wrong. You then need a lock, or a more complex lock-free queue.

## 12. Closing the ring: an ordering trap
- The producer sets a `closed` flag when it has no more messages.
- The consumer must still read all messages that were pushed before the close.
- Trap: the consumer sees an empty ring. Then it reads `closed == true`, and it stops. But a message could be pushed and the flag set between the two reads. Then a message is lost.
- Right order for the consumer: read `closed` first (acquire), then read `tail`.
- If `tail` shows a message, take it. Report end of data only if the ring is empty, and `closed` was already set before you read `tail`.
```c
ssize_t ring_pop(ring *r, void *buf, size_t size)
{
    bool closed = atomic_load_explicit(&r->closed, memory_order_acquire);
    size_t head = atomic_load_explicit(&r->head, memory_order_relaxed);
    size_t tail = atomic_load_explicit(&r->tail, memory_order_acquire);
    if (head == tail) {
        errno = closed ? EPIPE : EAGAIN;
        return -1;
    }
    /* copy the slot, then store head + 1 with release */
}
```
- The producer must set `closed` after the last push (release store). Then a consumer that sees `closed` also sees all earlier pushes.
- The test `test_ring_close_does_not_lose_last_message` is a stress test for this rule.
- It does not fail every time on a wrong order, because the window is very small. A review of the order is the real check.

## 13. Waiting: spin, yield, sleep
- Spinning (a loop that reads a flag again and again) wastes a processor. It is fast when the wait is very short.
- A loop with `sched_yield()` gives the processor to others.
- A loop with `nanosleep` for 100 microseconds uses little processor, but it adds delay.
- A good simple strategy: spin or yield for the first 100 tries, then sleep a short time. The module's `ring_push_wait` and `ring_pop_wait` do this.
- For long waits, use a real wait. Options are a process-shared semaphore or condition variable, a pipe or an `eventfd` for wake-up, or a futex (Linux).
- Do not use `sleep(1)` in a polling loop. It adds a delay of a second.

## 14. Process-shared locks and semaphores
- A `pthread_mutex_t` can work between processes. It must be in shared memory, and you must set the attribute `PTHREAD_PROCESS_SHARED`.
```c
pthread_mutexattr_t attr;
pthread_mutexattr_init(&attr);
pthread_mutexattr_setpshared(&attr, PTHREAD_PROCESS_SHARED);
pthread_mutexattr_setrobust(&attr, PTHREAD_MUTEX_ROBUST);   /* owner died: EOWNERDEAD */
pthread_mutex_init(&shared->lock, &attr);
pthread_mutexattr_destroy(&attr);
```
- Initialize it once, in the creator, before any other process uses it.
- If a process dies while it holds the lock, a normal mutex stays locked forever.
- A robust mutex returns `EOWNERDEAD` to the next locker. That locker can repair the data and call `pthread_mutex_consistent`.
- POSIX semaphores: `sem_init(&sem, 1, 0)` in shared memory (the `1` means shared between processes). Or use a named one with `sem_open("/name", O_CREAT, 0600, 0)`.
- `sem_wait` and `sem_post` give a sleeping wait without a spin.
- Link with `-pthread` for these functions on older systems.

## 15. Safety and trust
- Another process that maps the region can write anything at any time. A bug or an attacker there must not crash you.
- Copy data out of the region before you check it, then check the copy. If you check in place, the other side can change it after the check. This is a time-of-check to time-of-use race.
- Check lengths. The ring code checks `slot->length > size` before it copies. A length from shared memory is input from outside.
- Use mode `0600`. Use a name that includes something unique if many users run the program.
- `MAP_PRIVATE` plus `PROT_READ` is the way to give a reader only a view.

## 16. Other tools on Linux
- `memfd_create("name", MFD_CLOEXEC)` makes an anonymous file in memory. It has no name in `/dev/shm`. You can pass its descriptor to another process over a Unix socket. It is good when you do not want a global name.
- System V shared memory (`shmget`, `shmat`) is the older API. It still works. POSIX `shm_open` is simpler.
- Huge pages (`MAP_HUGETLB`) reduce overhead for very large regions.
- Check what a process maps with `cat /proc/PID/maps` (look for `/dev/shm/...`), or with `pmap PID`.

## Coming from another language
- Python: `multiprocessing.shared_memory.SharedMemory(name=..., create=True, size=...)` wraps `shm_open` and `mmap`. The `mmap` module is the C `mmap`.
- Java: `MappedByteBuffer` from `FileChannel.map`. Rust: crates such as `shared_memory`. Go: `syscall.Mmap`.
- All of them give you raw bytes. You still make the layout and the synchronization yourself, as in C.

## Project tasks
1. `region_create` (`TODO(1)`). Goal: create a new named region and map it. Hints: `shm_open` with `O_CREAT | O_EXCL`, `ftruncate`, `mmap`, `close`. On an error after `shm_open`, call `shm_unlink` and keep the first `errno`. Tests: the object has the right size and mode (no group or other bits). A second create fails with `EEXIST`. Writes through one mapping appear in a second mapping.
2. `region_open` (`TODO(2)`). Goal: open an existing region. Hints: `shm_open` without `O_CREAT`, check the size with `fstat` (`EINVAL` if too small), `mmap`, `close`. Tests: a mapping with a different address sees the same bytes. A larger size gives `EINVAL`. A missing name gives `ENOENT`.
3. `region_create_anonymous` (`TODO(3)`). Goal: shared memory for a `fork`ed child. Hints: `MAP_SHARED | MAP_ANONYMOUS`, `fd = -1`. Tests: the memory starts as zeros. A child writes, and the parent reads.
4. `region_destroy` (`TODO(4)`). Goal: `munmap` and, if a name is given, `shm_unlink`. Hints: try both, and return the first error. Tests: after the call the name is gone (`ENOENT`). The other mapping stays valid until it is unmapped.
5. `ring_init` (`TODO(5)`). Goal: set `head`, `tail` and `closed`. Hints: `atomic_init`. Tests: a new ring is empty and open. A second `ring_init` resets the ring.
6. `ring_push` (`TODO(6)`). Goal: add a message at the tail. Hints: follow the steps in the comment. The release store of `tail` is the last step. Tests: the first message, a full ring (`EAGAIN` at the ninth message), a message of 121 bytes (`EMSGSIZE`), 100 push-pop cycles that wrap around, a closed ring (`EPIPE`).
7. `ring_pop` (`TODO(7)`). Goal: remove the oldest message. Hints: load `closed` before `tail`. Do not remove a message that does not fit. Return the length. Tests: an empty ring (`EAGAIN`), first in first out, a message that is too long for the buffer stays in the ring (`EMSGSIZE`), an empty message, drain then `EPIPE`, 20000 messages between two processes in order, 300 rounds of "push two, close".
8. Explore (no `TODO`). Run `seq 1 5 | ./producer /demo`. In another terminal, look at `ls -l /dev/shm/demo` and at `cat /proc/PID/maps | grep demo`. Start the producer twice and read the `EEXIST` error. Kill the producer with `kill -9` and see the leftover in `/dev/shm`.

## Run the tests
```bash
cd solution
make test      # expect: 1287 passed, 0 failed  and  8 passed, 0 failed
make asan      # expect: the same two lines
```
In `project/`, the tests fail until you finish the tasks (`5 passed, 5 failed` and `3 passed, 5 failed`). A test that cannot continue (for example when `region_create` fails) stops early and counts one failure.

## Common mistakes
- You compare the result of `mmap` with `nullptr` or `0`, and not with `MAP_FAILED`.
- You forget `ftruncate`, and you get `SIGBUS` on the first write.
- You use a plain `int` or `volatile int` as a flag, and the data is not visible in time.
- You store a pointer in shared memory. It is wrong in the other process.
- You forget `shm_unlink`, and you leave a region in `/dev/shm` after a crash. The next run fails with `EEXIST`.
- You read `closed` after `tail`, and you lose the last message.
- You use one ring with two producers. The design allows exactly one.
- You trust a length field from shared memory without a check.

## Going further
- Add a version field and a magic number to the ring. Check them in `region_open` and in the consumer.
- Replace the polling wait with a process-shared semaphore or an `eventfd`, and measure the processor use.
- Make a ring for fixed-size structs (for example 64-byte records), and send 10 million of them. Compare the speed with a pipe.
- Port the ring to use `memfd_create`, and pass the descriptor over a Unix socket (`SCM_RIGHTS`).

## Verification status
Run on 2026-12-15 with GCC 14.2.0, Clang 19.1.7, glibc 2.41, Linux 6.12 (Debian 13), x86-64:
- `cd solution && make test`: `1287 passed, 0 failed` and `8 passed, 0 failed`. No warnings with `-std=c23 -Wall -Wextra -Wpedantic`. Run 4 times: the same result each time.
- `cd solution && make asan`: the same two lines. No sanitizer report.
- `valgrind -q --error-exitcode=9 ./test_shmring` on the solution: `1287 passed, 0 failed`, exit code 0.
- `clang -std=c23 -Wall -Wextra -Wpedantic -c` on the solution sources: no warnings.
- `cd project && make test`: builds with no warnings. Tests fail as designed (`5 passed, 5 failed` and `3 passed, 5 failed`).
- `diff -r solution/tests project/tests`: identical.
- Mutation check: I swapped the order in `ring_pop` (read `tail`, then `closed`) in a copy of the solution. The tests still passed 3 times out of 3. So the close-race test does not prove the order. The theory section states the rule.
- NOT RUN: ARM or other weak-memory processors, macOS or BSD, a non-glibc C library (musl), `ThreadSanitizer` (it does not see all shared-memory ordering between processes), `-lrt` builds on glibc older than 2.34, process-shared mutexes, semaphores, `memfd_create`, `msync` (all described only).
- NOT CHECKED against a source: the exact name rules of `shm_open` on every system, the `SIGBUS` rules for every file system, `ATOMIC_LONG_LOCK_FREE` on other architectures.

## Sources
Sources listed, not re-read for this module. Facts in the theory come from my own knowledge and from the behavior of the tests on glibc 2.41 and Linux 6.12.
- https://man7.org/linux/man-pages/man2/mmap.2.html (listed, not re-read: `mmap`, flags, `SIGBUS`; sections 3 and 5)
- https://man7.org/linux/man-pages/man3/shm_open.3.html and https://man7.org/linux/man-pages/man7/shm_overview.7.html (listed, not re-read: names, `/dev/shm`, linking; sections 4 and 6)
- https://man7.org/linux/man-pages/man2/ftruncate.2.html and https://man7.org/linux/man-pages/man2/msync.2.html (listed, not re-read: sections 4 and 7)
- https://man7.org/linux/man-pages/man2/memfd_create.2.html (listed, not re-read: section 16)
- https://man7.org/linux/man-pages/man3/pthread_mutexattr_setpshared.3.html and https://man7.org/linux/man-pages/man3/pthread_mutexattr_setrobust.3.html (listed, not re-read: section 14)
- https://man7.org/linux/man-pages/man7/sem_overview.7.html (listed, not re-read: section 14)
- https://en.cppreference.com/w/c/atomic (listed, not re-read: atomics and memory orders; sections 8, 9 and 11)
- https://en.cppreference.com/w/c/23 (listed, not re-read: C23 `nullptr`, `constexpr`, `static_assert`)
- https://www.open-std.org/jtc1/sc22/wg14/www/docs/n3220.pdf (listed, not re-read: C23 draft)
- https://pubs.opengroup.org/onlinepubs/9699919799/ (listed, not re-read: POSIX.1-2008)

Content without a source is the author's own design. The `shmring` API, the ring layout, the two programs, and the test set are the author's own design.
