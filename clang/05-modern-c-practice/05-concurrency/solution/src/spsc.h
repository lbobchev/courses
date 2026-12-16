#ifndef SPSC_H
#define SPSC_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

typedef struct spsc spsc;

spsc *spsc_new(size_t capacity);
void spsc_free(spsc *q);
bool spsc_push(spsc *q, uint32_t value);
bool spsc_pop(spsc *q, uint32_t *out);

#endif
