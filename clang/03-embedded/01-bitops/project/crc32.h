#ifndef CRC32_H
#define CRC32_H

#include <stddef.h>
#include <stdint.h>

void crc32_init(void);
uint32_t crc32_update(const uint8_t *data, size_t len);
uint32_t crc32_naive(const uint8_t *data, size_t len);
uint32_t swap32(uint32_t val);
unsigned bit_count32(uint32_t val);
bool is_power_of_two32(uint32_t val);
unsigned bit_width32(uint32_t val);

#endif
