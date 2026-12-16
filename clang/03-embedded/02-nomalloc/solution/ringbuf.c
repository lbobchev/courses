#include "ringbuf.h"

#include <stdbit.h>

static_assert(stdc_has_single_bit(RINGBUF_SIZE), "RINGBUF_SIZE must be a power of two");

constexpr size_t RINGBUF_MASK = RINGBUF_SIZE - 1;

void ringbuf_init(ringbuf_t *rb)
{
    rb->head = 0;
    rb->tail = 0;
}

bool ringbuf_push(ringbuf_t *rb, uint8_t byte)
{
    size_t next = (rb->tail + 1) & RINGBUF_MASK;
    if (next == rb->head)
        return false;
    rb->data[rb->tail] = byte;
    rb->tail = next;
    return true;
}

bool ringbuf_pop(ringbuf_t *rb, uint8_t *byte)
{
    if (rb->head == rb->tail)
        return false;
    *byte = rb->data[rb->head];
    rb->head = (rb->head + 1) & RINGBUF_MASK;
    return true;
}

size_t ringbuf_count(const ringbuf_t *rb)
{
    return (rb->tail - rb->head) & RINGBUF_MASK;
}

bool ringbuf_full(const ringbuf_t *rb)
{
    return ((rb->tail + 1) & RINGBUF_MASK) == rb->head;
}

bool ringbuf_empty(const ringbuf_t *rb)
{
    return rb->head == rb->tail;
}
