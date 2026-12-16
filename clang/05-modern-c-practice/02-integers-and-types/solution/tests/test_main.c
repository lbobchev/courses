#include "check.h"
#include "cmath.h"

#include <limits.h>
#include <math.h>
#include <stdlib.h>

static void test_add_i32(void)
{
    int32_t r = 0;
    CHECK(add_i32(2, 3, &r) && r == 5);
    CHECK(add_i32(INT32_MAX, 0, &r) && r == INT32_MAX);
    CHECK(!add_i32(INT32_MAX, 1, &r));
    CHECK(!add_i32(INT32_MIN, -1, &r));
}

static void test_mul_size_and_alloc(void)
{
    size_t r = 0;
    CHECK(mul_size(6, 7, &r) && r == 42);
    CHECK(!mul_size(SIZE_MAX, 2, &r));
    CHECK(!mul_size(SIZE_MAX / 2 + 1, 2, &r));
    int *p = alloc_array(10, sizeof *p);
    CHECK(p != nullptr);
    for (int i = 0; i < 10; i++) {
        CHECK(p[i] == 0);
    }
    free(p);
    CHECK(alloc_array(SIZE_MAX / 2, 4) == nullptr);
}

static void test_cmp_mixed(void)
{
    CHECK(cmp_int_unsigned(-1, 1u) == -1);
    CHECK(cmp_int_unsigned(1, 1u) == 0);
    CHECK(cmp_int_unsigned(2, 1u) == 1);
    CHECK(cmp_int_unsigned(INT_MIN, 0u) == -1);
    CHECK(cmp_int_unsigned(INT_MAX, UINT_MAX) == -1);
}

static void test_bits(void)
{
    CHECK(is_pow2_u32(1) && is_pow2_u32(1024));
    CHECK(!is_pow2_u32(0) && !is_pow2_u32(12));
    CHECK(next_pow2_u32(0) == 1);
    CHECK(next_pow2_u32(5) == 8);
    CHECK(next_pow2_u32(8) == 8);
    CHECK(next_pow2_u32(0x80000001u) == 0);
    CHECK(floor_log2_u32(1) == 0);
    CHECK(floor_log2_u32(1000) == 9);
    CHECK(floor_log2_u32(0) == 0);
    CHECK(popcount_u64(0) == 0);
    CHECK(popcount_u64(0xFFull) == 8);
    CHECK(popcount_u64(~0ull) == 64);
}

static void test_parse_u32(void)
{
    uint32_t v = 0;
    CHECK(parse_u32("0", &v) && v == 0);
    CHECK(parse_u32("4294967295", &v) && v == UINT32_MAX);
    CHECK(!parse_u32("4294967296", &v));
    CHECK(!parse_u32("-1", &v));
    CHECK(!parse_u32("", &v));
    CHECK(!parse_u32("12a", &v));
    CHECK(!parse_u32(" 12", &v));
    CHECK(!parse_u32("+5", &v));
}

static void test_u24(void)
{
    CHECK(add_u24_wrap(1, 2) == 3);
    CHECK(add_u24_wrap(0xFFFFFF, 1) == 0);
    CHECK(add_u24_wrap(0x800000, 0x800000) == 0);
    CHECK(add_u24_wrap(0x1000005, 1) == 6);
}

static void test_nearly_equal(void)
{
    CHECK(nearly_equal(1.0, 1.0, 1e-9));
    CHECK(nearly_equal(0.1 + 0.2, 0.3, 1e-9));
    CHECK(!(0.1 + 0.2 == 0.3));
    CHECK(!nearly_equal(1.0, 1.001, 1e-9));
    CHECK(nearly_equal(1e12, 1e12 + 1.0, 1e-9));
    CHECK(!nearly_equal(NAN, NAN, 1e-9));
    CHECK(nearly_equal(INFINITY, INFINITY, 1e-9));
    CHECK(nearly_equal(0.0, 0.0, 1e-9));
}

static void test_kahan(void)
{
    double v[10];
    for (int i = 0; i < 10; i++) {
        v[i] = 0.1;
    }
    double naive = 0.0;
    for (int i = 0; i < 10; i++) {
        naive += v[i];
    }
    CHECK(naive != 1.0);
    CHECK(sum_kahan(v, 10) == 1.0);
    CHECK(sum_kahan(v, 0) == 0.0);
}

int main(void)
{
    RUN(test_add_i32);
    RUN(test_mul_size_and_alloc);
    RUN(test_cmp_mixed);
    RUN(test_bits);
    RUN(test_parse_u32);
    RUN(test_u24);
    RUN(test_nearly_equal);
    RUN(test_kahan);
    return check_summary();
}
