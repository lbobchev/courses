#include "crc32.h"

#include <stdbit.h>

[[maybe_unused]] constexpr uint32_t CRC32_POLY = 0xEDB88320u;
[[maybe_unused]] constexpr uint32_t CRC32_INIT = 0xFFFFFFFFu;

// TODO(1): declare the lookup table: a static array of 256 uint32_t.

void crc32_init(void)
{
    // TODO(1): for each i in 0..255 start with crc = i.
    // Repeat 8 times: if the low bit is 1, crc = (crc >> 1) ^ CRC32_POLY, else crc >>= 1.
    // Store the result in table[i].
}

uint32_t crc32_update(const uint8_t *data, size_t len)
{
    // TODO(2): crc = CRC32_INIT. For each byte:
    // crc = (crc >> 8) ^ table[(crc ^ byte) & 0xFF]. Return crc ^ CRC32_INIT.
    (void)data;
    (void)len;
    return 0;
}

uint32_t crc32_naive(const uint8_t *data, size_t len)
{
    // TODO(3): same result as crc32_update, but with no table.
    // XOR the byte into crc, then run the 8 shift steps for each byte.
    (void)data;
    (void)len;
    return 0;
}

uint32_t swap32(uint32_t val)
{
    // TODO(4): reverse the 4 bytes of val with shifts and masks.
    (void)val;
    return 0;
}

unsigned bit_count32(uint32_t val)
{
    // TODO(5): use stdc_count_ones from <stdbit.h>.
    (void)val;
    return 99;
}

bool is_power_of_two32(uint32_t val)
{
    // TODO(5): use stdc_has_single_bit from <stdbit.h>.
    (void)val;
    return false;
}

unsigned bit_width32(uint32_t val)
{
    // TODO(5): use stdc_bit_width from <stdbit.h>.
    (void)val;
    return 99;
}
