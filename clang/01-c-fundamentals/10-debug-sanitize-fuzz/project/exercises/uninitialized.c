#include <stdio.h>
#include <stdlib.h>

int main(void)
{
    int *counts = malloc(4 * sizeof *counts);
    if (counts == nullptr) {
        return 1;
    }
    counts[0] = 1;
    if (counts[1] > 0) {
        printf("positive\n");
    } else {
        printf("not positive\n");
    }
    free(counts);
    return 0;
}
