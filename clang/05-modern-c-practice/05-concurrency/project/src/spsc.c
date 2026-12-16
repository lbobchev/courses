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
    /* TODO(1): capacity must be a power of two and at least 2, else nullptr.
       Allocate the struct (64-byte aligned) and the slots. Set mask to capacity - 1. */
    (void)capacity;
    return nullptr;
}

void spsc_free(spsc *q)
{
    /* TODO(1): free everything; accept nullptr. */
    (void)q;
}

bool spsc_push(spsc *q, uint32_t value)
{
    /* TODO(2): producer only. Read tail relaxed and head with acquire. Full when tail - head > mask.
       Write the slot, then store tail + 1 with release. */
    (void)q;
    (void)value;
    return false;
}

bool spsc_pop(spsc *q, uint32_t *out)
{
    /* TODO(2): consumer only. Read head relaxed and tail with acquire. Empty when equal.
       Read the slot, then store head + 1 with release. */
    (void)q;
    (void)out;
    return false;
}
