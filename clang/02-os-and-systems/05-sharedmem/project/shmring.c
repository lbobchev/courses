#define _GNU_SOURCE

#include "shmring.h"

#include <errno.h>
#include <fcntl.h>
#include <sched.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <time.h>
#include <unistd.h>

/* TODO(1): Create a new named shared-memory object and map it.
 *   1. shm_open(name, O_CREAT | O_EXCL | O_RDWR, 0600). O_EXCL makes a second create fail with EEXIST.
 *   2. ftruncate(fd, size). A new object has size 0, and a mapping of an empty object gives SIGBUS.
 *   3. mmap(nullptr, size, PROT_READ | PROT_WRITE, MAP_SHARED, fd, 0).
 *   4. close(fd). The mapping stays valid.
 * On success store the address in *addr and return 0. On error return -1 and keep the errno of the
 * first failure. If step 2 or 3 fails, also shm_unlink(name) so no half-made object stays. */
int region_create(const char *name, size_t size, void **addr)
{
    (void)name;
    (void)size;
    (void)addr;
    errno = ENOSYS;
    return -1;
}

/* TODO(2): Open an existing named object and map it.
 *   1. shm_open(name, O_RDWR, 0).
 *   2. fstat(fd, &info). If info.st_size is smaller than size, close fd and fail with errno EINVAL.
 *      (Touching a page past the end of the object gives SIGBUS.)
 *   3. mmap as in TODO(1), then close(fd).
 * Store the address in *addr and return 0, or return -1 with errno. */
int region_open(const char *name, size_t size, void **addr)
{
    (void)name;
    (void)size;
    (void)addr;
    errno = ENOSYS;
    return -1;
}

/* TODO(3): Map `size` bytes of anonymous memory that a child made by fork() shares with its parent.
 * Use mmap with PROT_READ | PROT_WRITE, MAP_SHARED | MAP_ANONYMOUS, fd -1. The memory is zero filled.
 * Store the address in *addr and return 0, or return -1 with errno. */
int region_create_anonymous(size_t size, void **addr)
{
    (void)size;
    (void)addr;
    errno = ENOSYS;
    return -1;
}

/* TODO(4): munmap(addr, size). If name is not nullptr, also shm_unlink(name).
 * Always try both. Return 0 if both worked. Return -1 and keep the errno of the first failure otherwise. */
int region_destroy(const char *name, void *addr, size_t size)
{
    (void)name;
    (void)addr;
    (void)size;
    errno = ENOSYS;
    return -1;
}

/* TODO(5): Set head to 0, tail to 0 and closed to false.
 * Use atomic_init. The memory is not shared with anyone yet, so no ordering is needed. */
void ring_init(ring *r)
{
    (void)r;
}

void ring_close(ring *r)
{
    atomic_store_explicit(&r->closed, true, memory_order_release);
}

bool ring_is_closed(const ring *r)
{
    return atomic_load_explicit(&r->closed, memory_order_acquire);
}

bool ring_is_empty(const ring *r)
{
    size_t tail = atomic_load_explicit(&r->tail, memory_order_acquire);
    size_t head = atomic_load_explicit(&r->head, memory_order_acquire);
    return head == tail;
}

/* TODO(6): Add one message at the tail. Return 0, or -1 with errno:
 *   EMSGSIZE if length is above RING_MSG_MAX; EPIPE if the ring is closed;
 *   EAGAIN if the ring is full (tail - head == RING_SLOTS).
 * Steps: tail = load(tail, relaxed) (only this side writes it); head = load(head, acquire);
 * copy into slots[tail % RING_SLOTS] (length, then the bytes); store(tail, tail + 1, release).
 * The release store is the moment the consumer can see the message. */
int ring_push(ring *r, const void *data, size_t length)
{
    (void)r;
    (void)data;
    (void)length;
    errno = ENOSYS;
    return -1;
}

/* TODO(7): Remove the oldest message into buf. Return its length, or -1 with errno:
 *   EAGAIN if the ring is empty and open; EPIPE if it is empty and closed;
 *   EMSGSIZE if the message is longer than size (leave the message in the ring).
 * Steps: read `closed` FIRST (acquire), then head (relaxed), then tail (acquire). If head == tail the
 * ring is empty. If you read `closed` after tail, a message that was pushed just before the close can
 * be missed. Copy the slot, then store(head, head + 1, release). */
ssize_t ring_pop(ring *r, void *buf, size_t size)
{
    (void)r;
    (void)buf;
    (void)size;
    errno = ENOSYS;
    return -1;
}

static void pause_briefly(unsigned attempt)
{
    if (attempt < 100) {
        sched_yield();
        return;
    }
    struct timespec ts = {.tv_nsec = 100'000};
    nanosleep(&ts, nullptr);
}

int ring_push_wait(ring *r, const void *data, size_t length)
{
    for (unsigned attempt = 0;; attempt++) {
        if (ring_push(r, data, length) == 0) {
            return 0;
        }
        if (errno != EAGAIN) {
            return -1;
        }
        pause_briefly(attempt);
    }
}

ssize_t ring_pop_wait(ring *r, void *buf, size_t size)
{
    for (unsigned attempt = 0;; attempt++) {
        ssize_t n = ring_pop(r, buf, size);
        if (n >= 0) {
            return n;
        }
        if (errno != EAGAIN) {
            return -1;
        }
        pause_briefly(attempt);
    }
}
