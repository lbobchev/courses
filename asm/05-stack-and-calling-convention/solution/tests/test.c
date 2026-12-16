#include <stdint.h>
#include <stddef.h>
#include <stdio.h>
#include <string.h>

uint64_t fact(uint64_t n);
uint64_t fib(uint64_t n);
int64_t sum7(int64_t a, int64_t b, int64_t c, int64_t d, int64_t e, int64_t f, int64_t g);
int64_t map_sum(int64_t (*fn)(int64_t), const int64_t *a, size_t n);
size_t u64_to_dec(uint64_t v, char *out);

int64_t clobber_cb(int64_t x);
int check_preserved(void (*fn)(void), int64_t a, int64_t b, int64_t c, int64_t *res);

static int passed, failed;
#define CHECK(c)                                                        \
    do {                                                                \
        if (c) passed++;                                                \
        else { failed++; printf("FAIL line %d: %s\n", __LINE__, #c); }  \
    } while (0)

static int64_t square(int64_t x) { return x * x; }

int main(void)
{
    CHECK(fact(0) == 1);
    CHECK(fact(1) == 1);
    CHECK(fact(5) == 120);
    CHECK(fact(10) == 3628800);
    CHECK(fact(20) == 2432902008176640000ULL);

    CHECK(fib(0) == 0);
    CHECK(fib(1) == 1);
    CHECK(fib(2) == 1);
    CHECK(fib(10) == 55);
    CHECK(fib(20) == 6765);
    CHECK(fib(25) == 75025);

    CHECK(sum7(1, 2, 3, 4, 5, 6, 7) == 28);
    CHECK(sum7(0, 0, 0, 0, 0, 0, 100) == 100);
    CHECK(sum7(-1, -2, -3, -4, -5, -6, -7) == -28);

    const int64_t v[] = {1, 2, 3, 4, 5};
    CHECK(map_sum(square, v, 5) == 55);
    CHECK(map_sum(square, v, 0) == 0);
    CHECK(map_sum(square, v, 1) == 1);
    CHECK(map_sum(clobber_cb, v, 5) == 35);
    CHECK(map_sum(clobber_cb, v, 3) == 15);

    char buf[32];
    memset(buf, 'Z', sizeof buf);
    CHECK(u64_to_dec(0, buf) == 1 && strcmp(buf, "0") == 0);
    CHECK(u64_to_dec(7, buf) == 1 && strcmp(buf, "7") == 0);
    CHECK(u64_to_dec(1234567890, buf) == 10 && strcmp(buf, "1234567890") == 0);
    CHECK(u64_to_dec(UINT64_MAX, buf) == 20 && strcmp(buf, "18446744073709551615") == 0);
    memset(buf, 'Z', sizeof buf);
    u64_to_dec(42, buf);
    CHECK(buf[3] == 'Z');

    int64_t res = 0;
    CHECK(check_preserved((void (*)(void))fact, 12, 0, 0, &res) == 1 && res == 479001600);
    CHECK(check_preserved((void (*)(void))fib, 15, 0, 0, &res) == 1 && res == 610);
    CHECK(check_preserved((void (*)(void))map_sum, (int64_t)(intptr_t)clobber_cb, (int64_t)(intptr_t)v, 5, &res) == 1 && res == 35);
    CHECK(check_preserved((void (*)(void))sum7, 1, 2, 3, &res) == 1);

    printf("%d passed, %d failed\n", passed, failed);
    return failed != 0;
}
