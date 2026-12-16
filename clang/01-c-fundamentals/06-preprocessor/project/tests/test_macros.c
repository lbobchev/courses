#include "../util_macros.h"

#include <stdio.h>
#include <string.h>

static int passed;
static int failed;

#define CHECK(cond)                                                         \
    do {                                                                    \
        if (cond) {                                                         \
            passed++;                                                       \
        } else {                                                            \
            failed++;                                                       \
            fprintf(stderr, "FAIL %s:%d: %s\n", __FILE__, __LINE__, #cond); \
        }                                                                   \
    } while (0)

#define VERSION 3
#define NAME hello

int main(void)
{
    int numbers[7];
    double values[3];
    CHECK(ARRAY_LEN(numbers) == 7);
    CHECK(ARRAY_LEN(values) == 3);

    CHECK(strcmp(STR(VERSION), "3") == 0);
    CHECK(strcmp(STR(NAME), "hello") == 0);
    CHECK(strcmp(STR(a + b), "a + b") == 0);

    CHECK(strcmp(STR(CONCAT(abc, def)), "abcdef") == 0);
    CHECK(strcmp(STR(CONCAT(NAME, VERSION)), "hello3") == 0);

    int a = 1;
    int b = 2;
    SWAP(a, b);
    CHECK(a == 2 && b == 1);
    double x = 1.5;
    double y = -2.5;
    SWAP(x, y);
    CHECK(x == -2.5 && y == 1.5);
    if (a > b)
        SWAP(a, b);
    else
        a = 100;
    CHECK(a == 1 && b == 2);

    CHECK(MAX(3, 4) == 4);
    CHECK(MAX(4, 3) == 4);
    CHECK(MAX(1 + 1, 1 + 2) == 3);
    CHECK(MAX(-1, -2) == -1);
    CHECK(2 * MAX(1, 2) == 4);

    CHECK(BIT(0) == 1);
    CHECK(BIT(5) == 32);
    CHECK(BIT(40) == 1099511627776ull);
    CHECK((BIT(3) | BIT(1)) == 10);

    printf("%d passed, %d failed\n", passed, failed);
    return failed == 0 ? 0 : 1;
}
