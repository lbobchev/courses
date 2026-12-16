#include "spsc.h"

#include <stdalign.h>
#include <stdatomic.h>
#include <stdbit.h>
#include <stdlib.h>

struct spsc {
    uint32_t *slots;
    size_t mask;
    alignas(64) atomic_size_t head;
    alignas(64) atomic_size_t tail;
};

spsc *spsc_new(size_t capacity)
{
    if (capacity < 2 || !stdc_has_single_bit(capacity)) {
        return nullptr;
    }
    spsc *q = aligned_alloc(64, sizeof *q);
    if (q == nullptr) {
        return nullptr;
    }
    q->slots = calloc(capacity, sizeof *q->slots);
    if (q->slots == nullptr) {
        free(q);
        return nullptr;
    }
    q->mask = capacity - 1;
    atomic_init(&q->head, 0);
    atomic_init(&q->tail, 0);
    return q;
}

void spsc_free(spsc *q)
{
    if (q == nullptr) {
        return;
    }
    free(q->slots);
    free(q);
}

bool spsc_push(spsc *q, uint32_t value)
{
    size_t tail = atomic_load_explicit(&q->tail, memory_order_relaxed);
    size_t head = atomic_load_explicit(&q->head, memory_order_acquire);
    if (tail - head > q->mask) {
        return false;
    }
    q->slots[tail & q->mask] = value;
    atomic_store_explicit(&q->tail, tail + 1, memory_order_release);
    return true;
}

bool spsc_pop(spsc *q, uint32_t *out)
{
    size_t head = atomic_load_explicit(&q->head, memory_order_relaxed);
    size_t tail = atomic_load_explicit(&q->tail, memory_order_acquire);
    if (head == tail) {
        return false;
    }
    *out = q->slots[head & q->mask];
    atomic_store_explicit(&q->head, head + 1, memory_order_release);
    return true;
}
