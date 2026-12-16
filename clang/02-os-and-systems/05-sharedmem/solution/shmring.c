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

int region_create(const char *name, size_t size, void **addr)
{
    int fd = shm_open(name, O_CREAT | O_EXCL | O_RDWR, 0600);
    if (fd == -1) {
        return -1;
    }
    if (ftruncate(fd, (off_t)size) == -1) {
        int saved = errno;
        close(fd);
        shm_unlink(name);
        errno = saved;
        return -1;
    }
    void *mapped = mmap(nullptr, size, PROT_READ | PROT_WRITE, MAP_SHARED, fd, 0);
    int saved = errno;
    close(fd);
    if (mapped == MAP_FAILED) {
        shm_unlink(name);
        errno = saved;
        return -1;
    }
    *addr = mapped;
    return 0;
}

int region_open(const char *name, size_t size, void **addr)
{
    int fd = shm_open(name, O_RDWR, 0);
    if (fd == -1) {
        return -1;
    }
    struct stat info;
    if (fstat(fd, &info) == -1) {
        int saved = errno;
        close(fd);
        errno = saved;
        return -1;
    }
    if ((size_t)info.st_size < size) {
        close(fd);
        errno = EINVAL;
        return -1;
    }
    void *mapped = mmap(nullptr, size, PROT_READ | PROT_WRITE, MAP_SHARED, fd, 0);
    int saved = errno;
    close(fd);
    if (mapped == MAP_FAILED) {
        errno = saved;
        return -1;
    }
    *addr = mapped;
    return 0;
}

int region_create_anonymous(size_t size, void **addr)
{
    void *mapped = mmap(nullptr, size, PROT_READ | PROT_WRITE, MAP_SHARED | MAP_ANONYMOUS, -1, 0);
    if (mapped == MAP_FAILED) {
        return -1;
    }
    *addr = mapped;
    return 0;
}

int region_destroy(const char *name, void *addr, size_t size)
{
    int result = 0;
    int first_errno = 0;
    if (munmap(addr, size) == -1) {
        result = -1;
        first_errno = errno;
    }
    if (name != nullptr && shm_unlink(name) == -1 && result == 0) {
        result = -1;
        first_errno = errno;
    }
    if (result == -1) {
        errno = first_errno;
    }
    return result;
}

void ring_init(ring *r)
{
    atomic_init(&r->head, 0);
    atomic_init(&r->tail, 0);
    atomic_init(&r->closed, false);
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

int ring_push(ring *r, const void *data, size_t length)
{
    if (length > RING_MSG_MAX) {
        errno = EMSGSIZE;
        return -1;
    }
    if (ring_is_closed(r)) {
        errno = EPIPE;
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

ssize_t ring_pop(ring *r, void *buf, size_t size)
{
    bool closed = atomic_load_explicit(&r->closed, memory_order_acquire);
    size_t head = atomic_load_explicit(&r->head, memory_order_relaxed);
    size_t tail = atomic_load_explicit(&r->tail, memory_order_acquire);
    if (head == tail) {
        errno = closed ? EPIPE : EAGAIN;
        return -1;
    }
    const ring_slot *slot = &r->slots[head % RING_SLOTS];
    if (slot->length > size) {
        errno = EMSGSIZE;
        return -1;
    }
    size_t length = slot->length;
    memcpy(buf, slot->data, length);
    atomic_store_explicit(&r->head, head + 1, memory_order_release);
    return (ssize_t)length;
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
