#include <stdint.h>
#include <stdio.h>

int64_t sum_array(const int64_t *a, uint64_t n);
int64_t max_i64(const int64_t *a, uint64_t n);
uint64_t fib_iter(uint64_t n);
uint64_t my_strlen(const char *s);

static int passed, failed;
#define CHECK(c)                                                        \
    do {                                                                \
        if (c) passed++;                                                \
        else { failed++; printf("FAIL line %d: %s\n", __LINE__, #c); }  \
    } while (0)

int main(void)
{
    int64_t a[5] = {4, -9, 100, 7, -1};
    CHECK(sum_array(a, 5) == 101);
    CHECK(sum_array(a, 0) == 0);
    CHECK(sum_array(a + 1, 1) == -9);

    CHECK(max_i64(a, 5) == 100);
    CHECK(max_i64(a + 4, 1) == -1);
    CHECK(max_i64(a, 0) == INT64_MIN);
    int64_t neg[3] = {-5, -2, -8};
    CHECK(max_i64(neg, 3) == -2);

    CHECK(fib_iter(0) == 0);
    CHECK(fib_iter(1) == 1);
    CHECK(fib_iter(2) == 1);
    CHECK(fib_iter(10) == 55);
    CHECK(fib_iter(50) == 12586269025ULL);
    CHECK(fib_iter(93) == 12200160415121876738ULL);

    CHECK(my_strlen("") == 0);
    CHECK(my_strlen("a") == 1);
    CHECK(my_strlen("hello, world") == 12);

    printf("%d passed, %d failed\n", passed, failed);
    return failed != 0;
}
