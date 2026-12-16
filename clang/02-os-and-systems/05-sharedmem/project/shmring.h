#ifndef SHMRING_H
#define SHMRING_H

#include <stdalign.h>
#include <stdatomic.h>
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <sys/types.h>

constexpr size_t RING_SLOTS = 8;
constexpr size_t RING_MSG_MAX = 120;

typedef struct {
    uint32_t length;
    char data[RING_MSG_MAX];
} ring_slot;

typedef struct {
    alignas(64) atomic_size_t head;
    alignas(64) atomic_size_t tail;
    alignas(64) atomic_bool closed;
    ring_slot slots[RING_SLOTS];
} ring;

[[nodiscard]] int region_create(const char *name, size_t size, void **addr);
[[nodiscard]] int region_open(const char *name, size_t size, void **addr);
[[nodiscard]] int region_create_anonymous(size_t size, void **addr);
[[nodiscard]] int region_destroy(const char *name, void *addr, size_t size);

void ring_init(ring *r);
void ring_close(ring *r);
bool ring_is_closed(const ring *r);
bool ring_is_empty(const ring *r);
[[nodiscard]] int ring_push(ring *r, const void *data, size_t length);
[[nodiscard]] ssize_t ring_pop(ring *r, void *buf, size_t size);
[[nodiscard]] int ring_push_wait(ring *r, const void *data, size_t length);
[[nodiscard]] ssize_t ring_pop_wait(ring *r, void *buf, size_t size);

#endif
