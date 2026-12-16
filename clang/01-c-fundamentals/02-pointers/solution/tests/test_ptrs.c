#include "../ptrs.h"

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

#define REQUIRE(cond)                                                       \
    do {                                                                    \
        if (cond) {                                                         \
            passed++;                                                       \
        } else {                                                            \
            failed++;                                                       \
            fprintf(stderr, "FAIL %s:%d: %s\n", __FILE__, __LINE__, #cond); \
            return;                                                         \
        }                                                                   \
    } while (0)

static void test_swap(void)
{
    int a = 1;
    int b = 2;
    swap_ints(&a, &b);
    CHECK(a == 2 && b == 1);
    swap_ints(&a, &a);
    CHECK(a == 2);
}

static void test_find_max(void)
{
    int v[] = {3, 9, 4, 9, 1};
    const int *m = find_max(v, v + 5);
    CHECK(m == &v[1]);
    CHECK(find_max(v, v) == nullptr);
    CHECK(find_max(v + 4, v + 5) == &v[4]);
    int neg[] = {-5, -2, -9};
    CHECK(find_max(neg, neg + 3) == &neg[1]);
}

static void check_reverse(const char *in, const char *out)
{
    char buf[32];
    strcpy(buf, in);
    str_reverse(buf);
    CHECK(strcmp(buf, out) == 0);
}

static void test_reverse(void)
{
    check_reverse("hello", "olleh");
    check_reverse("abcd", "dcba");
    check_reverse("x", "x");
    check_reverse("", "");
    check_reverse("a b", "b a");
    str_reverse(nullptr);
    CHECK(true);
}

static void test_split(void)
{
    size_t n = 99;
    char **t = str_split("apple,banana,cherry", ',', &n);
    REQUIRE(t != nullptr);
    CHECK(n == 3);
    REQUIRE(n == 3);
    CHECK(strcmp(t[0], "apple") == 0);
    CHECK(strcmp(t[1], "banana") == 0);
    CHECK(strcmp(t[2], "cherry") == 0);
    str_split_free(t, n);
}

static void test_split_empty_tokens(void)
{
    size_t n = 99;
    char **t = str_split("a,,b,", ',', &n);
    REQUIRE(t != nullptr);
    REQUIRE(n == 4);
    CHECK(strcmp(t[0], "a") == 0);
    CHECK(strcmp(t[1], "") == 0);
    CHECK(strcmp(t[2], "b") == 0);
    CHECK(strcmp(t[3], "") == 0);
    str_split_free(t, n);

    t = str_split("", ',', &n);
    REQUIRE(t != nullptr);
    REQUIRE(n == 1);
    CHECK(strcmp(t[0], "") == 0);
    str_split_free(t, n);

    t = str_split("single", ',', &n);
    REQUIRE(t != nullptr);
    REQUIRE(n == 1);
    CHECK(strcmp(t[0], "single") == 0);
    str_split_free(t, n);
}

static void test_split_bad_arguments(void)
{
    size_t n = 99;
    CHECK(str_split(nullptr, ',', &n) == nullptr);
    CHECK(n == 0);
    CHECK(str_split("a,b", ',', nullptr) == nullptr);
    str_split_free(nullptr, 0);
    CHECK(true);
}

int main(void)
{
    test_swap();
    test_find_max();
    test_reverse();
    test_split();
    test_split_empty_tokens();
    test_split_bad_arguments();
    printf("%d passed, %d failed\n", passed, failed);
    return failed == 0 ? 0 : 1;
}
