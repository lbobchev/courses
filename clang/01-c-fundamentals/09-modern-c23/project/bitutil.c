#include "bitutil.h"

#include <stdbit.h>

static_assert(__STDC_ENDIAN_NATIVE__ == __STDC_ENDIAN_LITTLE__ || __STDC_ENDIAN_NATIVE__ == __STDC_ENDIAN_BIG__);

/* TODO(5): Return the number of 1 bits. Use stdc_count_ones from <stdbit.h>. */
unsigned bits_popcount(uint32_t value)
{
    (void)value;
    return 99;
}

/* TODO(5): True when exactly one bit is set. Use stdc_has_single_bit. */
bool bits_is_pow2(uint32_t value)
{
    (void)value;
    return false;
}

/* TODO(5): Smallest power of two >= value. 0 gives 1. Return false (and keep *out) when the result
 * does not fit in 32 bits, that is when value > 0x80000000. Use stdc_bit_ceil for the rest. */
bool bits_ceil_pow2(uint32_t value, uint32_t *out)
{
    (void)value;
    (void)out;
    return false;
}

/* TODO(5): Number of bits needed to write value (0 gives 0, 5 gives 3). Use stdc_bit_width. */
unsigned bits_width(uint32_t value)
{
    (void)value;
    return 99;
}

/* TODO(5): Index of the lowest 1 bit, or -1 for 0. Use stdc_trailing_zeros. */
int bits_lowest_set(uint32_t value)
{
    (void)value;
    return -2;
}

/* TODO(5): Return the bits [pos, pos + width) of value, moved to bit 0.
 * width 0 or pos >= 32 gives 0. A width that goes past bit 31 is cut. width 32 needs a full mask:
 * do not shift 1 by 32. */
uint32_t bits_extract(uint32_t value, unsigned pos, unsigned width)
{
    (void)value;
    (void)pos;
    (void)width;
    return 0xDEADBEEF;
}

/* TODO(5): Rotate value left by count bits. count is reduced modulo 32.
 * Do not shift by 32 (that is undefined): treat count 0 as a special case. */
uint32_t bits_rotl(uint32_t value, unsigned count)
{
    (void)value;
    (void)count;
    return 0xDEADBEEF;
}

/* TODO(6): Convert to u24. Return false when value > U24_MAX and keep *out. */
bool u24_from_u32(uint32_t value, u24 *out)
{
    (void)value;
    (void)out;
    return true;
}

/* TODO(6): Convert a u24 to uint32_t. */
uint32_t u24_to_u32(u24 value)
{
    (void)value;
    return 0xDEADBEEF;
}

/* TODO(6): a + b. Unsigned _BitInt(24) arithmetic wraps at 2^24 (no promotion to int). */
u24 u24_add_wrap(u24 a, u24 b)
{
    (void)a;
    (void)b;
    return 7;
}

/* TODO(6): Add a and b in uint32_t. Return false (keep *out) if the sum is above U24_MAX. */
bool u24_add_checked(u24 a, u24 b, u24 *out)
{
    (void)a;
    (void)b;
    (void)out;
    return true;
}
