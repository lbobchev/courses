#include <stdint.h>
#include <stdio.h>

int checked_add(int64_t a, int64_t b, int64_t *out);
int checked_mul(int64_t a, int64_t b, int64_t *out);
int add_carry(uint64_t a, uint64_t b, uint64_t *out);
uint64_t popcount64(uint64_t x);
int64_t divmod(int64_t a, int64_t b, int64_t *rem);

static int passed, failed;
#define CHECK(c)                                                        \
    do {                                                                \
        if (c) passed++;                                                \
        else { failed++; printf("FAIL line %d: %s\n", __LINE__, #c); }  \
    } while (0)

int main(void)
{
    int64_t r = 0;
    CHECK(checked_add(2, 3, &r) == 0 && r == 5);
    CHECK(checked_add(-7, 3, &r) == 0 && r == -4);
    CHECK(checked_add(INT64_MAX, 1, &r) == 1);
    CHECK(checked_add(INT64_MIN, -1, &r) == 1);
    CHECK(checked_add(INT64_MAX, INT64_MIN, &r) == 0 && r == -1);

    CHECK(checked_mul(6, 7, &r) == 0 && r == 42);
    CHECK(checked_mul(-6, 7, &r) == 0 && r == -42);
    CHECK(checked_mul(INT64_MAX, 2, &r) == 1);
    CHECK(checked_mul(INT64_MIN, -1, &r) == 1);
    CHECK(checked_mul(1LL << 31, 1LL << 31, &r) == 0 && r == (1LL << 62));
    CHECK(checked_mul(1LL << 32, 1LL << 31, &r) == 1);

    uint64_t u = 0;
    CHECK(add_carry(1, 2, &u) == 0 && u == 3);
    CHECK(add_carry(UINT64_MAX, 1, &u) == 1 && u == 0);
    CHECK(add_carry(UINT64_MAX, UINT64_MAX, &u) == 1 && u == UINT64_MAX - 1);

    CHECK(popcount64(0) == 0);
    CHECK(popcount64(1) == 1);
    CHECK(popcount64(0xFF) == 8);
    CHECK(popcount64(UINT64_MAX) == 64);
    CHECK(popcount64(0x8000000000000001ULL) == 2);
    CHECK(popcount64(0x0123456789ABCDEFULL) == 32);

    int64_t rem = 99;
    CHECK(divmod(17, 5, &rem) == 3 && rem == 2);
    CHECK(divmod(-17, 5, &rem) == -3 && rem == -2);
    CHECK(divmod(17, -5, &rem) == -3 && rem == 2);
    CHECK(divmod(0, 9, &rem) == 0 && rem == 0);

    printf("%d passed, %d failed\n", passed, failed);
    return failed != 0;
}
