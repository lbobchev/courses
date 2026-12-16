#include <stdio.h>
#include <stdlib.h>

int main(void)
{
    int *values = malloc(4 * sizeof *values);
    if (values == nullptr) {
        return 1;
    }
    volatile int index = 4;
    values[index] = 99;
    printf("wrote past the end\n");
    free(values);
    return 0;
}
