#include "cmath.h"

#include <stdlib.h>

bool add_i32(int32_t a, int32_t b, int32_t *result)
{
    /* TODO(1): return true and store the sum only when it fits. Use ckd_add from <stdckdint.h>. */
    (void)a;
    (void)b;
    (void)result;
    return false;
}

bool mul_size(size_t a, size_t b, size_t *result)
{
    /* TODO(2): checked multiply with ckd_mul. Used by alloc_array. */
    (void)a;
    (void)b;
    (void)result;
    return false;
}

void *alloc_array(size_t count, size_t elem_size)
{
    /* TODO(2): return zeroed memory for count * elem_size bytes, or nullptr on overflow. */
    (void)count;
    (void)elem_size;
    return nullptr;
}

int cmp_int_unsigned(int a, unsigned b)
{
    /* TODO(3): compare the true mathematical values. Return -1, 0, or 1. */
    (void)a;
    (void)b;
    return 99;
}

bool is_pow2_u32(uint32_t x)
{
    /* TODO(4): use <stdbit.h>: stdc_has_single_bit. */
    (void)x;
    return false;
}

uint32_t next_pow2_u32(uint32_t x)
{
    /* TODO(4): smallest power of two >= x, or 0 when it does not fit. Use stdc_bit_ceil; it is undefined when the result does not fit. */
    (void)x;
    return 99;
}

unsigned floor_log2_u32(uint32_t x)
{
    /* TODO(4): floor of log2, with 0 for x == 0. Use stdc_bit_width. */
    (void)x;
    return 99;
}

unsigned popcount_u64(uint64_t x)
{
    /* TODO(4): number of one bits. Use stdc_count_ones. */
    (void)x;
    return 99;
}

bool parse_u32(const char *s, uint32_t *out)
{
    /* TODO(5): accept only decimal digits, no sign, no spaces, and no overflow. */
    (void)s;
    (void)out;
    return true;
}

uint32_t add_u24_wrap(uint32_t a, uint32_t b)
{
    /* TODO(6): add modulo 2^24 with the type unsigned _BitInt(24). */
    (void)a;
    (void)b;
    return 99;
}

bool nearly_equal(double a, double b, double rel_tol)
{
    /* TODO(7): relative comparison. NaN is never equal; equal infinities are equal. */
    (void)a;
    (void)b;
    (void)rel_tol;
    return a == b;
}

double sum_kahan(const double *v, size_t n)
{
    /* TODO(8): compensated (Kahan) summation. */
    double sum = 0.0;
    for (size_t i = 0; i < n; i++) {
        sum += v[i];
    }
    return sum;
}
