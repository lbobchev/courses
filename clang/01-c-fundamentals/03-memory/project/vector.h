#ifndef VECTOR_H
#define VECTOR_H

#include <stdbool.h>
#include <stddef.h>

typedef struct {
    int *data;
    size_t size;
    size_t capacity;
} int_vector;

void int_vector_init(int_vector *v);
[[nodiscard]] bool int_vector_reserve(int_vector *v, size_t capacity);
[[nodiscard]] bool int_vector_push(int_vector *v, int value);
[[nodiscard]] bool int_vector_pop(int_vector *v, int *out);
[[nodiscard]] bool int_vector_shrink_to_fit(int_vector *v);
int int_vector_get(const int_vector *v, size_t index);
void int_vector_set(int_vector *v, size_t index, int value);
void int_vector_destroy(int_vector *v);

#endif
