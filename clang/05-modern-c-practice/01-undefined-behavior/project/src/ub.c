#include "ub.h"

#include <string.h>

static const int powers[8] = {1, 2, 4, 8, 16, 32, 64, 128};

int avg_of_two(int a, int b)
{
    /* TODO(1): a + b can overflow int. Return the correct average. */
    return (a + b) / 2;
}

uint32_t low_bits_mask(unsigned n)
{
    /* TODO(2): n can be 32. Shifting a 32-bit value by 32 is undefined. */
    return (UINT32_C(1) << n) - 1;
}

int first_char_or_default(const char *s, int dflt)
{
    /* TODO(3): s can be NULL. Do not read through it before the test. */
    int c = (unsigned char)*s;
    if (s == NULL) {
        return dflt;
    }
    return c;
}

int checked_lookup(size_t i, int *out)
{
    /* TODO(4): fix the off-by-one in the bounds test. */
    if (i > 8) {
        return -1;
    }
    *out = powers[i];
    return 0;
}

uint32_t read_u32_le(const unsigned char *buf, size_t off)
{
    /* TODO(5): this cast breaks alignment and aliasing rules. Build the value from bytes. */
    return *(const uint32_t *)(buf + off);
}

int mean_of(const int *v, size_t n)
{
    /* TODO(6): n can be 0. Also, the sum of ints can overflow. */
    int sum = 0;
    for (size_t i = 0; i < n; i++) {
        sum += v[i];
    }
    return sum / (int)n;
}

int double_to_int_saturating(double d)
{
    /* TODO(7): an out of range or NaN double has no defined int value. Saturate; NaN gives 0. */
    return (int)d;
}

unsigned checksum7(const unsigned char *src, size_t n)
{
    /* TODO(8): a variable length array of size 0 is undefined. Remove the copy. */
    unsigned char tmp[n];
    memcpy(tmp, src, n);
    unsigned sum = 0;
    for (size_t i = 0; i < n; i++) {
        sum += tmp[i] & 0x7Fu;
    }
    return sum & 0x7Fu;
}
