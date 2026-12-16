#include "evq.h"

void evq_init(evq_t *q)
{
    *q = (evq_t){};
}

bool evq_push(evq_t *q, event_t ev)
{
    // TODO(1): if count == EVQ_CAPACITY, increment dropped and return false.
    // Otherwise store ev at (head + count) % EVQ_CAPACITY, increment count, return true.
    (void)q;
    (void)ev;
    return false;
}

bool evq_pop(evq_t *q, event_t *out)
{
    // TODO(1): return false when empty. Otherwise copy items[head] to *out,
    // advance head modulo EVQ_CAPACITY, decrement count, return true.
    (void)q;
    (void)out;
    return false;
}

size_t evq_count(const evq_t *q)
{
    return q->count;
}

uint32_t evq_dropped(const evq_t *q)
{
    return q->dropped;
}
