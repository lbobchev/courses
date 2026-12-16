#ifndef BITUTIL_H
#define BITUTIL_H

#include <stdbool.h>
#include <stdint.h>

typedef unsigned _BitInt(24) u24;

constexpr uint32_t U24_MAX = 0xFFFFFFu;

unsigned bits_popcount(uint32_t value);
bool bits_is_pow2(uint32_t value);
[[nodiscard]] bool bits_ceil_pow2(uint32_t value, uint32_t *out);
unsigned bits_width(uint32_t value);
int bits_lowest_set(uint32_t value);
uint32_t bits_extract(uint32_t value, unsigned pos, unsigned width);
uint32_t bits_rotl(uint32_t value, unsigned count);

[[nodiscard]] bool u24_from_u32(uint32_t value, u24 *out);
uint32_t u24_to_u32(u24 value);
u24 u24_add_wrap(u24 a, u24 b);
[[nodiscard]] bool u24_add_checked(u24 a, u24 b, u24 *out);

#endif
