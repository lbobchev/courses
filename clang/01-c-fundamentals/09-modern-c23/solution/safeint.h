#ifndef SAFEINT_H
#define SAFEINT_H

#include <stddef.h>
#include <stdint.h>

typedef enum : unsigned char {
    INT_OK,
    INT_OVERFLOW,
    INT_DIV_ZERO,
    INT_BAD_ARG,
} int_status;

[[nodiscard]] int_status safe_add_i32(int32_t a, int32_t b, int32_t *out);
[[nodiscard]] int_status safe_sub_i32(int32_t a, int32_t b, int32_t *out);
[[nodiscard]] int_status safe_mul_i32(int32_t a, int32_t b, int32_t *out);
[[nodiscard]] int_status safe_div_i32(int32_t a, int32_t b, int32_t *out);
[[nodiscard]] int_status safe_sum_u32(const uint32_t *values, size_t count, uint32_t *out);
[[nodiscard]] int_status safe_array_bytes(size_t count, size_t element_size, size_t *out);
const char *int_status_text(int_status status);

#endif
