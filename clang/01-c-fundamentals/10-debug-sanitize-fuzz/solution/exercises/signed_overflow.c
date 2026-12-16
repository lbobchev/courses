#include <limits.h>
#include <stdio.h>

int main(void)
{
    volatile int big = INT_MAX;
    volatile int shift = 33;
    int sum = big + 1;
    int shifted = 1 << shift;
    printf("%d %d\n", sum, shifted);
    return 0;
}
