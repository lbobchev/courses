#ifndef COUNTER_H
#define COUNTER_H

#include <stdbool.h>
#include <stddef.h>

typedef struct {
    size_t lines;
    size_t words;
    size_t bytes;
    bool in_word;
} counts;

extern const char wc_version[];

void counts_init(counts *c);
void counts_add(counts *c, const char *data, size_t len);
size_t counts_calls(void);

#endif
