#ifndef EVQ_H
#define EVQ_H

#include <stddef.h>
#include <stdint.h>

typedef struct {
    uint8_t id;
    uint16_t data;
} event_t;

constexpr size_t EVQ_CAPACITY = 8;

typedef struct {
    event_t items[EVQ_CAPACITY];
    size_t head;
    size_t count;
    uint32_t dropped;
} evq_t;

void evq_init(evq_t *q);
bool evq_push(evq_t *q, event_t ev);
bool evq_pop(evq_t *q, event_t *out);
size_t evq_count(const evq_t *q);
uint32_t evq_dropped(const evq_t *q);

#endif
