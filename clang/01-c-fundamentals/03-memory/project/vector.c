#include "vector.h"

#include <stdckdint.h>
#include <stdlib.h>

/* TODO(1): Set data to nullptr and size and capacity to 0. */
void int_vector_init(int_vector *v)
{
    (void)v;
}

/* TODO(2): Make room for at least `capacity` elements.
 * Do nothing and return true if the vector is already big enough.
 * Compute the byte count with ckd_mul; return false on overflow.
 * Call realloc and keep the result in a new variable. If it is nullptr, return false
 * and leave the vector as it was. */
bool int_vector_reserve(int_vector *v, size_t capacity)
{
    (void)v;
    (void)capacity;
    return false;
}

/* TODO(3): Append value. When size == capacity, grow: 4 elements at first, then double.
 * Use ckd_mul for the doubling. Return false when growing fails. */
bool int_vector_push(int_vector *v, int value)
{
    (void)v;
    (void)value;
    return false;
}

/* TODO(4): Remove the last element. Store it in *out when out is not nullptr.
 * Return false when the vector is empty. */
bool int_vector_pop(int_vector *v, int *out)
{
    (void)v;
    (void)out;
    return false;
}

/* TODO(5): Make capacity equal to size. Free the buffer when size is 0.
 * On realloc failure return false and keep the old buffer. */
bool int_vector_shrink_to_fit(int_vector *v)
{
    (void)v;
    return false;
}

int int_vector_get(const int_vector *v, size_t index)
{
    return v->data[index];
}

void int_vector_set(int_vector *v, size_t index, int value)
{
    v->data[index] = value;
}

/* TODO(6): Free the buffer and reset the vector to the state that init makes.
 * Calling destroy twice must be safe. */
void int_vector_destroy(int_vector *v)
{
    (void)v;
}
