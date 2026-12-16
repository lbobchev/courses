#ifndef CMATH_H
#define CMATH_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

bool add_i32(int32_t a, int32_t b, int32_t *result);
bool mul_size(size_t a, size_t b, size_t *result);
void *alloc_array(size_t count, size_t elem_size);
int cmp_int_unsigned(int a, unsigned b);
bool is_pow2_u32(uint32_t x);
uint32_t next_pow2_u32(uint32_t x);
unsigned floor_log2_u32(uint32_t x);
unsigned popcount_u64(uint64_t x);
bool parse_u32(const char *s, uint32_t *out);
uint32_t add_u24_wrap(uint32_t a, uint32_t b);
bool nearly_equal(double a, double b, double rel_tol);
double sum_kahan(const double *v, size_t n);

#endif
