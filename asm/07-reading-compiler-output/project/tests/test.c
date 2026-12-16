#include <stddef.h>
#include <stdint.h>
#include <stdio.h>

struct item {
    int id;
    int qty;
    long price;
};

long abs_diff(long a, long b);
unsigned clamp_u(unsigned x, unsigned lo, unsigned hi);
long sum_pos(const int *a, long n);
long find_byte(const unsigned char *p, unsigned char c, long n);
long total_price(const struct item *it, long n);

static int passed, failed;
#define CHECK(c)                                                        \
    do {                                                                \
        if (c) passed++;                                                \
        else { failed++; printf("FAIL line %d: %s\n", __LINE__, #c); }  \
    } while (0)

int main(void)
{
    CHECK(abs_diff(10, 3) == 7);
    CHECK(abs_diff(3, 10) == 7);
    CHECK(abs_diff(-5, 5) == 10);
    CHECK(abs_diff(5, 5) == 0);
    CHECK(abs_diff(-9000000000L, 9000000000L) == 18000000000L);

    CHECK(clamp_u(5, 10, 20) == 10);
    CHECK(clamp_u(15, 10, 20) == 15);
    CHECK(clamp_u(25, 10, 20) == 20);
    CHECK(clamp_u(0xF0000000u, 10, 20) == 20);
    CHECK(clamp_u(0xF0000000u, 0x80000000u, 0xFFFFFFFFu) == 0xF0000000u);

    int a[6] = {3, -4, 5, 0, -1, 2000000000};
    CHECK(sum_pos(a, 6) == 2000000008L);
    CHECK(sum_pos(a, 0) == 0);
    CHECK(sum_pos(a + 1, 1) == 0);
    int big[3] = {2000000000, 2000000000, 2000000000};
    CHECK(sum_pos(big, 3) == 6000000000L);

    unsigned char s[8] = {'a', 'b', 'c', 'd', 'c', 0, 255, 'z'};
    CHECK(find_byte(s, 'c', 8) == 2);
    CHECK(find_byte(s, 'z', 8) == 7);
    CHECK(find_byte(s, 'q', 8) == -1);
    CHECK(find_byte(s, 'c', 0) == -1);
    CHECK(find_byte(s, 255, 8) == 6);
    CHECK(find_byte(s, 'z', 7) == -1);

    struct item it[3] = {{1, 2, 10}, {2, 3, 100}, {3, 1, 5000000000L}};
    CHECK(total_price(it, 3) == 5000000320L);
    CHECK(total_price(it, 0) == 0);
    CHECK(total_price(it, 1) == 20);

    printf("%d passed, %d failed\n", passed, failed);
    return failed != 0;
}
