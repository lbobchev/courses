#include "vector.h"

#include <stdio.h>

int main(void)
{
    int_vector v;
    int_vector_init(&v);
    for (int i = 0; i < 10; i++) {
        if (!int_vector_push(&v, i * i)) {
            fprintf(stderr, "out of memory\n");
            int_vector_destroy(&v);
            return 1;
        }
    }
    for (size_t i = 0; i < v.size; i++) {
        printf("%d ", int_vector_get(&v, i));
    }
    printf("\nsize=%zu capacity=%zu\n", v.size, v.capacity);
    int_vector_destroy(&v);
    return 0;
}
