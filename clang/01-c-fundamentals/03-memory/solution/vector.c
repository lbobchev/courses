#include "vector.h"

#include <stdckdint.h>
#include <stdlib.h>

void int_vector_init(int_vector *v)
{
    *v = (int_vector){.data = nullptr, .size = 0, .capacity = 0};
}

bool int_vector_reserve(int_vector *v, size_t capacity)
{
    if (capacity <= v->capacity) {
        return true;
    }
    size_t bytes;
    if (ckd_mul(&bytes, capacity, sizeof *v->data)) {
        return false;
    }
    int *grown = realloc(v->data, bytes);
    if (grown == nullptr) {
        return false;
    }
    v->data = grown;
    v->capacity = capacity;
    return true;
}

bool int_vector_push(int_vector *v, int value)
{
    if (v->size == v->capacity) {
        size_t wanted = v->capacity == 0 ? 4 : v->capacity;
        if (v->capacity != 0 && ckd_mul(&wanted, v->capacity, (size_t)2)) {
            return false;
        }
        if (!int_vector_reserve(v, wanted)) {
            return false;
        }
    }
    v->data[v->size++] = value;
    return true;
}

bool int_vector_pop(int_vector *v, int *out)
{
    if (v->size == 0) {
        return false;
    }
    v->size--;
    if (out != nullptr) {
        *out = v->data[v->size];
    }
    return true;
}

bool int_vector_shrink_to_fit(int_vector *v)
{
    if (v->size == v->capacity) {
        return true;
    }
    if (v->size == 0) {
        free(v->data);
        v->data = nullptr;
        v->capacity = 0;
        return true;
    }
    int *smaller = realloc(v->data, v->size * sizeof *v->data);
    if (smaller == nullptr) {
        return false;
    }
    v->data = smaller;
    v->capacity = v->size;
    return true;
}

int int_vector_get(const int_vector *v, size_t index)
{
    return v->data[index];
}

void int_vector_set(int_vector *v, size_t index, int value)
{
    v->data[index] = value;
}

void int_vector_destroy(int_vector *v)
{
    free(v->data);
    int_vector_init(v);
}
