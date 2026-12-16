#include "check.h"
#include "ub.h"

#include <limits.h>
#include <math.h>

static void test_avg(void)
{
    CHECK(avg_of_two(2, 4) == 3);
    CHECK(avg_of_two(INT_MAX, INT_MAX) == INT_MAX);
    CHECK(avg_of_two(INT_MIN, INT_MIN) == INT_MIN);
}

static void test_mask(void)
{
    CHECK(low_bits_mask(0) == 0u);
    CHECK(low_bits_mask(8) == 0xFFu);
    CHECK(low_bits_mask(31) == 0x7FFFFFFFu);
    CHECK(low_bits_mask(32) == 0xFFFFFFFFu);
}

static void test_first_char(void)
{
    CHECK(first_char_or_default("abc", '?') == 'a');
    CHECK(first_char_or_default("", '?') == 0);
    CHECK(first_char_or_default(NULL, '?') == '?');
}

static void test_lookup(void)
{
    int v = -1;
    CHECK(checked_lookup(0, &v) == 0 && v == 1);
    CHECK(checked_lookup(7, &v) == 0 && v == 128);
    CHECK(checked_lookup(8, &v) == -1);
    CHECK(checked_lookup(1000, &v) == -1);
}

static void test_read_u32(void)
{
    unsigned char buf[16] = {0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15};
    CHECK(read_u32_le(buf, 0) == 0x03020100u);
    CHECK(read_u32_le(buf, 1) == 0x04030201u);
    CHECK(read_u32_le(buf, 3) == 0x06050403u);
}

static void test_mean(void)
{
    int v[] = {2, 4, 9};
    CHECK(mean_of(v, 3) == 5);
    CHECK(mean_of(v, 0) == 0);
    CHECK(mean_of(NULL, 0) == 0);
}

static void test_double_to_int(void)
{
    CHECK(double_to_int_saturating(3.9) == 3);
    CHECK(double_to_int_saturating(-3.9) == -3);
    CHECK(double_to_int_saturating(1e20) == INT_MAX);
    CHECK(double_to_int_saturating(-1e20) == INT_MIN);
    CHECK(double_to_int_saturating(NAN) == 0);
}

static void test_checksum7(void)
{
    const unsigned char d[] = {0x81, 0x02, 0xFF};
    CHECK(checksum7(d, 0) == 0);
    CHECK(checksum7(d, 3) == ((0x01u + 0x02u + 0x7Fu) & 0x7Fu));
}

int main(void)
{
    RUN(test_avg);
    RUN(test_mask);
    RUN(test_first_char);
    RUN(test_lookup);
    RUN(test_read_u32);
    RUN(test_mean);
    RUN(test_double_to_int);
    RUN(test_checksum7);
    return check_summary();
}
