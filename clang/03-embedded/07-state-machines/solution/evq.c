#include "evq.h"

void evq_init(evq_t *q)
{
    *q = (evq_t){};
}

bool evq_push(evq_t *q, event_t ev)
{
    if (q->count == EVQ_CAPACITY) {
        q->dropped++;
        return false;
    }
    q->items[(q->head + q->count) % EVQ_CAPACITY] = ev;
    q->count++;
    return true;
}

bool evq_pop(evq_t *q, event_t *out)
{
    if (q->count == 0)
        return false;
    *out = q->items[q->head];
    q->head = (q->head + 1) % EVQ_CAPACITY;
    q->count--;
    return true;
}

size_t evq_count(const evq_t *q)
{
    return q->count;
}

uint32_t evq_dropped(const evq_t *q)
{
    return q->dropped;
}
