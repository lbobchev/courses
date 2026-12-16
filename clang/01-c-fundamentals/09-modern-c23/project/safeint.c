#include "safeint.h"

#include <stdckdint.h>

/* TODO(1): Add a and b. ckd_add(&result, a, b) returns true when the true sum does not fit in
 * result, and it still stores the wrapped value. Use a local variable for result and write to
 * *out only on success. Return INT_OVERFLOW or INT_OK. */
int_status safe_add_i32(int32_t a, int32_t b, int32_t *out)
{
    (void)a;
    (void)b;
    (void)out;
    return INT_BAD_ARG;
}

/* TODO(1): The same with ckd_sub. */
int_status safe_sub_i32(int32_t a, int32_t b, int32_t *out)
{
    (void)a;
    (void)b;
    (void)out;
    return INT_BAD_ARG;
}

/* TODO(1): The same with ckd_mul. */
int_status safe_mul_i32(int32_t a, int32_t b, int32_t *out)
{
    (void)a;
    (void)b;
    (void)out;
    return INT_BAD_ARG;
}

/* TODO(2): Divide a by b. b == 0 gives INT_DIV_ZERO. INT32_MIN / -1 does not fit: INT_OVERFLOW.
 * Leave *out unchanged on every error. */
int_status safe_div_i32(int32_t a, int32_t b, int32_t *out)
{
    (void)a;
    (void)b;
    (void)out;
    return INT_BAD_ARG;
}

/* TODO(3): Sum count values with ckd_add into a local total. values == nullptr with count > 0 is
 * INT_BAD_ARG. Overflow gives INT_OVERFLOW. Write *out only on success. */
int_status safe_sum_u32(const uint32_t *values, size_t count, uint32_t *out)
{
    (void)values;
    (void)count;
    (void)out;
    return INT_BAD_ARG;
}

/* TODO(3): count * element_size with ckd_mul on size_t. Use it before malloc. */
int_status safe_array_bytes(size_t count, size_t element_size, size_t *out)
{
    (void)count;
    (void)element_size;
    (void)out;
    return INT_BAD_ARG;
}

/* TODO(4): Return "ok", "overflow", "division by zero" or "bad argument" for the four statuses.
 * Use a switch with no default and call unreachable() after it. */
const char *int_status_text(int_status status)
{
    (void)status;
    return "";
}
