#ifndef UB_H
#define UB_H

#include <stddef.h>
#include <stdint.h>

int avg_of_two(int a, int b);
uint32_t low_bits_mask(unsigned n);
int first_char_or_default(const char *s, int dflt);
int checked_lookup(size_t i, int *out);
uint32_t read_u32_le(const unsigned char *buf, size_t off);
int mean_of(const int *v, size_t n);
int double_to_int_saturating(double d);
unsigned checksum7(const unsigned char *src, size_t n);

#endif
