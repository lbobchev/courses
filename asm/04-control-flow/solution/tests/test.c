#include <stdint.h>
#include <stddef.h>
#include <stdio.h>
#include <string.h>

size_t my_strlen(const char *s);
char *my_strchr(const char *s, int c);
int compare_i64(int64_t a, int64_t b);
int compare_u64(uint64_t a, uint64_t b);
int64_t clamp_i64(int64_t x, int64_t lo, int64_t hi);
int calc(int op, int64_t a, int64_t b, int64_t *out);

static int passed, failed;
#define CHECK(c)                                                        \
    do {                                                                \
        if (c) passed++;                                                \
        else { failed++; printf("FAIL line %d: %s\n", __LINE__, #c); }  \
    } while (0)

int main(void)
{
    CHECK(my_strlen("") == 0);
    CHECK(my_strlen("a") == 1);
    CHECK(my_strlen("hello, world") == 12);
    char big[1001];
    memset(big, 'x', 1000);
    big[1000] = '\0';
    CHECK(my_strlen(big) == 1000);

    const char *s = "banana";
    CHECK(my_strchr(s, 'b') == s);
    CHECK(my_strchr(s, 'n') == s + 2);
    CHECK(my_strchr(s, 'z') == nullptr);
    CHECK(my_strchr(s, '\0') == s + 6);
    CHECK(my_strchr("", 'a') == nullptr);
    CHECK(my_strchr(s, 'a' + 256) == s + 1);

    CHECK(compare_i64(1, 2) == -1);
    CHECK(compare_i64(2, 2) == 0);
    CHECK(compare_i64(3, 2) == 1);
    CHECK(compare_i64(-1, 1) == -1);
    CHECK(compare_i64(INT64_MIN, INT64_MAX) == -1);
    CHECK(compare_i64(INT64_MAX, INT64_MIN) == 1);

    CHECK(compare_u64(1, 2) == -1);
    CHECK(compare_u64(2, 2) == 0);
    CHECK(compare_u64(3, 2) == 1);
    CHECK(compare_u64((uint64_t)-1, 1) == 1);
    CHECK(compare_u64(0, UINT64_MAX) == -1);

    CHECK(clamp_i64(5, 0, 10) == 5);
    CHECK(clamp_i64(-5, 0, 10) == 0);
    CHECK(clamp_i64(50, 0, 10) == 10);
    CHECK(clamp_i64(-7, -10, -3) == -7);
    CHECK(clamp_i64(INT64_MIN, -1, 1) == -1);
    CHECK(clamp_i64(INT64_MAX, -1, 1) == 1);

    int64_t r = 99;
    CHECK(calc(0, 40, 2, &r) == 0 && r == 42);
    CHECK(calc(1, 40, 2, &r) == 0 && r == 38);
    CHECK(calc(2, 6, 7, &r) == 0 && r == 42);
    CHECK(calc(3, 85, 2, &r) == 0 && r == 42);
    CHECK(calc(3, -85, 2, &r) == 0 && r == -42);
    CHECK(calc(4, 17, 5, &r) == 0 && r == 2);
    CHECK(calc(4, -17, 5, &r) == 0 && r == -2);
    r = 99;
    CHECK(calc(3, 1, 0, &r) == 1 && r == 99);
    CHECK(calc(4, 1, 0, &r) == 1 && r == 99);
    CHECK(calc(5, 1, 1, &r) == 2 && r == 99);
    CHECK(calc(-1, 1, 1, &r) == 2 && r == 99);
    CHECK(calc(1000000, 1, 1, &r) == 2 && r == 99);

    printf("%d passed, %d failed\n", passed, failed);
    return failed != 0;
}
