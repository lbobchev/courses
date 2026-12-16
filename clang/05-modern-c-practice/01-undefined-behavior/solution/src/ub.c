#include "ub.h"

#include <limits.h>
#include <math.h>

static const int powers[8] = {1, 2, 4, 8, 16, 32, 64, 128};

int avg_of_two(int a, int b)
{
    return (int)(((int64_t)a + b) / 2);
}

uint32_t low_bits_mask(unsigned n)
{
    if (n >= 32) {
        return UINT32_MAX;
    }
    return (UINT32_C(1) << n) - 1;
}

int first_char_or_default(const char *s, int dflt)
{
    if (s == NULL) {
        return dflt;
    }
    return (unsigned char)*s;
}

int checked_lookup(size_t i, int *out)
{
    if (i >= sizeof powers / sizeof powers[0]) {
        return -1;
    }
    *out = powers[i];
    return 0;
}

uint32_t read_u32_le(const unsigned char *buf, size_t off)
{
    return (uint32_t)buf[off] | (uint32_t)buf[off + 1] << 8 |
           (uint32_t)buf[off + 2] << 16 | (uint32_t)buf[off + 3] << 24;
}

int mean_of(const int *v, size_t n)
{
    if (n == 0) {
        return 0;
    }
    int64_t sum = 0;
    for (size_t i = 0; i < n; i++) {
        sum += v[i];
    }
    return (int)(sum / (int64_t)n);
}

int double_to_int_saturating(double d)
{
    if (isnan(d)) {
        return 0;
    }
    if (d >= (double)INT_MAX) {
        return INT_MAX;
    }
    if (d <= (double)INT_MIN) {
        return INT_MIN;
    }
    return (int)d;
}

unsigned checksum7(const unsigned char *src, size_t n)
{
    unsigned sum = 0;
    for (size_t i = 0; i < n; i++) {
        sum += src[i] & 0x7Fu;
    }
    return sum & 0x7Fu;
}
