#include "cmath.h"

#include <math.h>
#include <stdbit.h>
#include <stdckdint.h>
#include <stdlib.h>

bool add_i32(int32_t a, int32_t b, int32_t *result)
{
    return !ckd_add(result, a, b);
}

bool mul_size(size_t a, size_t b, size_t *result)
{
    return !ckd_mul(result, a, b);
}

void *alloc_array(size_t count, size_t elem_size)
{
    size_t total = 0;
    if (!mul_size(count, elem_size, &total)) {
        return nullptr;
    }
    return calloc(count, elem_size);
}

int cmp_int_unsigned(int a, unsigned b)
{
    if (a < 0) {
        return -1;
    }
    unsigned ua = (unsigned)a;
    return (ua > b) - (ua < b);
}

bool is_pow2_u32(uint32_t x)
{
    return stdc_has_single_bit(x);
}

uint32_t next_pow2_u32(uint32_t x)
{
    if (x > (UINT32_C(1) << 31)) {
        return 0;
    }
    return stdc_bit_ceil(x);
}

unsigned floor_log2_u32(uint32_t x)
{
    return x == 0 ? 0 : stdc_bit_width(x) - 1;
}

unsigned popcount_u64(uint64_t x)
{
    return stdc_count_ones(x);
}

bool parse_u32(const char *s, uint32_t *out)
{
    if (s == nullptr || *s == '\0') {
        return false;
    }
    uint32_t value = 0;
    for (; *s != '\0'; s++) {
        if (*s < '0' || *s > '9') {
            return false;
        }
        if (ckd_mul(&value, value, UINT32_C(10)) ||
            ckd_add(&value, value, (uint32_t)(*s - '0'))) {
            return false;
        }
    }
    *out = value;
    return true;
}

uint32_t add_u24_wrap(uint32_t a, uint32_t b)
{
    unsigned _BitInt(24) x = (unsigned _BitInt(24))a;
    unsigned _BitInt(24) y = (unsigned _BitInt(24))b;
    unsigned _BitInt(24) sum = x + y;
    return (uint32_t)sum;
}

bool nearly_equal(double a, double b, double rel_tol)
{
    if (a == b) {
        return true;
    }
    if (isnan(a) || isnan(b) || isinf(a) || isinf(b)) {
        return false;
    }
    double scale = fmax(fabs(a), fabs(b));
    return fabs(a - b) <= rel_tol * scale;
}

double sum_kahan(const double *v, size_t n)
{
    double sum = 0.0;
    double comp = 0.0;
    for (size_t i = 0; i < n; i++) {
        double y = v[i] - comp;
        double t = sum + y;
        comp = (t - sum) - y;
        sum = t;
    }
    return sum;
}
