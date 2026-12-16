#include "safeint.h"

#include <stdckdint.h>

int_status safe_add_i32(int32_t a, int32_t b, int32_t *out)
{
    int32_t result;
    if (ckd_add(&result, a, b)) {
        return INT_OVERFLOW;
    }
    *out = result;
    return INT_OK;
}

int_status safe_sub_i32(int32_t a, int32_t b, int32_t *out)
{
    int32_t result;
    if (ckd_sub(&result, a, b)) {
        return INT_OVERFLOW;
    }
    *out = result;
    return INT_OK;
}

int_status safe_mul_i32(int32_t a, int32_t b, int32_t *out)
{
    int32_t result;
    if (ckd_mul(&result, a, b)) {
        return INT_OVERFLOW;
    }
    *out = result;
    return INT_OK;
}

int_status safe_div_i32(int32_t a, int32_t b, int32_t *out)
{
    if (b == 0) {
        return INT_DIV_ZERO;
    }
    if (a == INT32_MIN && b == -1) {
        return INT_OVERFLOW;
    }
    *out = a / b;
    return INT_OK;
}

int_status safe_sum_u32(const uint32_t *values, size_t count, uint32_t *out)
{
    if (values == nullptr && count > 0) {
        return INT_BAD_ARG;
    }
    uint32_t total = 0;
    for (size_t i = 0; i < count; i++) {
        if (ckd_add(&total, total, values[i])) {
            return INT_OVERFLOW;
        }
    }
    *out = total;
    return INT_OK;
}

int_status safe_array_bytes(size_t count, size_t element_size, size_t *out)
{
    size_t bytes;
    if (ckd_mul(&bytes, count, element_size)) {
        return INT_OVERFLOW;
    }
    *out = bytes;
    return INT_OK;
}

const char *int_status_text(int_status status)
{
    switch (status) {
    case INT_OK:       return "ok";
    case INT_OVERFLOW: return "overflow";
    case INT_DIV_ZERO: return "division by zero";
    case INT_BAD_ARG:  return "bad argument";
    }
    unreachable();
}
