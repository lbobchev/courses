#include "../vector.h"

#include <stdint.h>
#include <stdio.h>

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

static void test_init(void)
{
    int_vector v = {.data = (int *)1, .size = 7, .capacity = 9};
    int_vector_init(&v);
    CHECK(v.data == nullptr);
    CHECK(v.size == 0);
    CHECK(v.capacity == 0);
}

static void test_push_1000(void)
{
    int_vector v = {};
    int_vector_init(&v);
    for (int i = 0; i < 1000; i++) {
        REQUIRE(int_vector_push(&v, i * 3));
    }
    REQUIRE(v.size == 1000);
    CHECK(v.capacity >= 1000);
    bool all_equal = true;
    for (size_t i = 0; i < 1000; i++) {
        if (int_vector_get(&v, i) != (int)i * 3) {
            all_equal = false;
        }
    }
    CHECK(all_equal);
    int_vector_destroy(&v);
    CHECK(v.data == nullptr);
    CHECK(v.size == 0);
    CHECK(v.capacity == 0);
}

static void test_growth_is_geometric(void)
{
    int_vector v = {};
    int_vector_init(&v);
    size_t reallocations = 0;
    size_t last_capacity = 0;
    for (int i = 0; i < 1000; i++) {
        REQUIRE(int_vector_push(&v, i));
        if (v.capacity != last_capacity) {
            reallocations++;
            last_capacity = v.capacity;
        }
    }
    CHECK(reallocations <= 12);
    int_vector_destroy(&v);
}

static void test_set_and_get(void)
{
    int_vector v = {};
    int_vector_init(&v);
    REQUIRE(int_vector_push(&v, 1));
    REQUIRE(int_vector_push(&v, 2));
    int_vector_set(&v, 0, 10);
    CHECK(int_vector_get(&v, 0) == 10);
    CHECK(int_vector_get(&v, 1) == 2);
    int_vector_destroy(&v);
}

static void test_reserve(void)
{
    int_vector v = {};
    int_vector_init(&v);
    REQUIRE(int_vector_reserve(&v, 100));
    CHECK(v.capacity >= 100);
    CHECK(v.size == 0);
    int *before = v.data;
    REQUIRE(int_vector_reserve(&v, 10));
    CHECK(v.data == before);
    CHECK(v.capacity >= 100);
    REQUIRE(int_vector_push(&v, 5));
    CHECK(v.data == before);
    int_vector_destroy(&v);
}

static void test_reserve_overflow_keeps_vector(void)
{
    int_vector v = {};
    int_vector_init(&v);
    REQUIRE(int_vector_push(&v, 42));
    int *before = v.data;
    size_t capacity_before = v.capacity;
    CHECK(!int_vector_reserve(&v, SIZE_MAX / sizeof(int) + 1));
    CHECK(v.data == before);
    CHECK(v.capacity == capacity_before);
    CHECK(v.size == 1);
    CHECK(int_vector_get(&v, 0) == 42);
    int_vector_destroy(&v);
}

static void test_pop(void)
{
    int_vector v = {};
    int_vector_init(&v);
    int out = -1;
    CHECK(!int_vector_pop(&v, &out));
    CHECK(out == -1);
    REQUIRE(int_vector_push(&v, 7));
    REQUIRE(int_vector_push(&v, 8));
    CHECK(int_vector_pop(&v, &out));
    CHECK(out == 8);
    CHECK(v.size == 1);
    CHECK(int_vector_pop(&v, nullptr));
    CHECK(v.size == 0);
    int_vector_destroy(&v);
}

static void test_shrink(void)
{
    int_vector v = {};
    int_vector_init(&v);
    for (int i = 0; i < 10; i++) {
        REQUIRE(int_vector_push(&v, i));
    }
    REQUIRE(int_vector_shrink_to_fit(&v));
    CHECK(v.capacity == 10);
    CHECK(int_vector_get(&v, 9) == 9);

    while (int_vector_pop(&v, nullptr)) {
    }
    REQUIRE(int_vector_shrink_to_fit(&v));
    CHECK(v.data == nullptr);
    CHECK(v.capacity == 0);
    int_vector_destroy(&v);
}

static void test_destroy_twice(void)
{
    int_vector v = {};
    int_vector_init(&v);
    REQUIRE(int_vector_push(&v, 1));
    int_vector_destroy(&v);
    int_vector_destroy(&v);
    CHECK(v.data == nullptr);
}

int main(void)
{
    test_init();
    test_push_1000();
    test_growth_is_geometric();
    test_set_and_get();
    test_reserve();
    test_reserve_overflow_keeps_vector();
    test_pop();
    test_shrink();
    test_destroy_twice();
    printf("%d passed, %d failed\n", passed, failed);
    return failed == 0 ? 0 : 1;
}
