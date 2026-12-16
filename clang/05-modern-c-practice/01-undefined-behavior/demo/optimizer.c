#include <limits.h>
#include <stdint.h>
#include <stdio.h>

__attribute__((noinline)) int will_not_overflow(int x)
{
    return x + 1 > x;
}

__attribute__((noinline)) int set_and_read(int *i, float *f)
{
    *i = 1;
    *f = 2.0f;
    return *i;
}

int main(void)
{
    printf("will_not_overflow(INT_MAX) = %d\n", will_not_overflow(INT_MAX));
    union {
        int i;
        float f;
    } u = {0};
    printf("set_and_read via cast alias = %d\n", set_and_read(&u.i, (float *)&u.i));
    return 0;
}
