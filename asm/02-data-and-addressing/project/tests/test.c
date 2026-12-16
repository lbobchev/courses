#include <stdint.h>
#include <stdio.h>
#include <string.h>

int64_t sum_i64(const int64_t *a, size_t n);
int64_t sum_i32(const int32_t *a, size_t n);
void copy_bytes(void *dst, const void *src, size_t n);
uint32_t load_be32(const uint8_t *p);
uint64_t counter_next(void);

static int passed, failed;
#define CHECK(c)                                                        \
    do {                                                                \
        if (c) passed++;                                                \
        else { failed++; printf("FAIL line %d: %s\n", __LINE__, #c); }  \
    } while (0)

int main(void)
{
    int64_t a[5] = {1, 2, 3, 4, -20};
    CHECK(sum_i64(a, 5) == -10);
    CHECK(sum_i64(a, 0) == 0);
    CHECK(sum_i64(a, 1) == 1);

    int32_t b[4] = {-1, 2000000000, 2000000000, -5};
    CHECK(sum_i32(b, 4) == 3999999994LL);
    CHECK(sum_i32(b, 0) == 0);

    uint8_t src[9] = {1, 2, 3, 4, 5, 6, 7, 8, 9};
    uint8_t dst[11];
    memset(dst, 0xEE, sizeof dst);
    copy_bytes(dst + 1, src, 9);
    CHECK(memcmp(dst + 1, src, 9) == 0);
    CHECK(dst[0] == 0xEE && dst[10] == 0xEE);
    copy_bytes(dst, src, 0);
    CHECK(dst[0] == 0xEE);

    uint8_t be[4] = {0x12, 0x34, 0x56, 0x78};
    CHECK(load_be32(be) == 0x12345678u);
    uint8_t be2[4] = {0xFF, 0, 0, 1};
    CHECK(load_be32(be2) == 0xFF000001u);

    CHECK(counter_next() == 1);
    CHECK(counter_next() == 2);
    CHECK(counter_next() == 3);

    printf("%d passed, %d failed\n", passed, failed);
    return failed != 0;
}
