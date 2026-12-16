#include "bitutil.h"

#include <stdbit.h>

static_assert(__STDC_ENDIAN_NATIVE__ == __STDC_ENDIAN_LITTLE__ || __STDC_ENDIAN_NATIVE__ == __STDC_ENDIAN_BIG__);

unsigned bits_popcount(uint32_t value)
{
    return stdc_count_ones(value);
}

bool bits_is_pow2(uint32_t value)
{
    return stdc_has_single_bit(value);
}

bool bits_ceil_pow2(uint32_t value, uint32_t *out)
{
    if (value > UINT32_C(0x80000000)) {
        return false;
    }
    *out = value == 0 ? 1 : stdc_bit_ceil(value);
    return true;
}

unsigned bits_width(uint32_t value)
{
    return stdc_bit_width(value);
}

int bits_lowest_set(uint32_t value)
{
    return value == 0 ? -1 : (int)stdc_trailing_zeros(value);
}

uint32_t bits_extract(uint32_t value, unsigned pos, unsigned width)
{
    if (width == 0 || pos >= 32) {
        return 0;
    }
    if (width > 32 - pos) {
        width = 32 - pos;
    }
    uint32_t mask = width == 32 ? UINT32_MAX : (UINT32_C(1) << width) - 1;
    return (value >> pos) & mask;
}

uint32_t bits_rotl(uint32_t value, unsigned count)
{
    count %= 32;
    if (count == 0) {
        return value;
    }
    return (value << count) | (value >> (32 - count));
}

bool u24_from_u32(uint32_t value, u24 *out)
{
    if (value > U24_MAX) {
        return false;
    }
    *out = (u24)value;
    return true;
}

uint32_t u24_to_u32(u24 value)
{
    return (uint32_t)value;
}

u24 u24_add_wrap(u24 a, u24 b)
{
    return a + b;
}

bool u24_add_checked(u24 a, u24 b, u24 *out)
{
    uint32_t sum = u24_to_u32(a) + u24_to_u32(b);
    if (sum > U24_MAX) {
        return false;
    }
    *out = (u24)sum;
    return true;
}
