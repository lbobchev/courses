#include "ringbuf.h"

#include <stdbit.h>

// TODO(5): add a static_assert that RINGBUF_SIZE is a power of two (stdc_has_single_bit).

[[maybe_unused]] constexpr size_t RINGBUF_MASK = RINGBUF_SIZE - 1;

void ringbuf_init(ringbuf_t *rb)
{
    // TODO(1): set head and tail to 0.
    (void)rb;
}

bool ringbuf_push(ringbuf_t *rb, uint8_t byte)
{
    // TODO(1): next = (tail + 1) & RINGBUF_MASK. If next == head the buffer is full.
    // Otherwise store the byte at tail, set tail = next, return true.
    (void)rb;
    (void)byte;
    return false;
}

bool ringbuf_pop(ringbuf_t *rb, uint8_t *byte)
{
    // TODO(1): if head == tail return false. Else read data[head], advance head, return true.
    (void)rb;
    (void)byte;
    return false;
}

size_t ringbuf_count(const ringbuf_t *rb)
{
    // TODO(1): (tail - head) & RINGBUF_MASK.
    (void)rb;
    return 99;
}

bool ringbuf_full(const ringbuf_t *rb)
{
    // TODO(1): true when (tail + 1) & RINGBUF_MASK == head.
    (void)rb;
    return false;
}

bool ringbuf_empty(const ringbuf_t *rb)
{
    // TODO(1): true when head == tail.
    (void)rb;
    return false;
}
