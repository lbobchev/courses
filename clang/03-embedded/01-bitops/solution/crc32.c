#include "crc32.h"

#include <stdbit.h>

constexpr uint32_t CRC32_POLY = 0xEDB88320u;
constexpr uint32_t CRC32_INIT = 0xFFFFFFFFu;

static uint32_t table[256];
static bool table_ready = false;

void crc32_init(void)
{
    for (uint32_t i = 0; i < 256; i++) {
        uint32_t crc = i;
        for (int bit = 0; bit < 8; bit++) {
            if (crc & 1)
                crc = (crc >> 1) ^ CRC32_POLY;
            else
                crc >>= 1;
        }
        table[i] = crc;
    }
    table_ready = true;
}

uint32_t crc32_update(const uint8_t *data, size_t len)
{
    if (!table_ready)
        crc32_init();

    uint32_t crc = CRC32_INIT;
    for (size_t i = 0; i < len; i++) {
        uint8_t index = (uint8_t)((crc ^ data[i]) & 0xFF);
        crc = (crc >> 8) ^ table[index];
    }
    return crc ^ CRC32_INIT;
}

uint32_t crc32_naive(const uint8_t *data, size_t len)
{
    uint32_t crc = CRC32_INIT;
    for (size_t i = 0; i < len; i++) {
        crc ^= data[i];
        for (int bit = 0; bit < 8; bit++) {
            if (crc & 1)
                crc = (crc >> 1) ^ CRC32_POLY;
            else
                crc >>= 1;
        }
    }
    return crc ^ CRC32_INIT;
}

uint32_t swap32(uint32_t val)
{
    return (val << 24) |
           ((val & 0x0000FF00u) << 8) |
           ((val & 0x00FF0000u) >> 8) |
           (val >> 24);
}

unsigned bit_count32(uint32_t val)
{
    return stdc_count_ones(val);
}

bool is_power_of_two32(uint32_t val)
{
    return stdc_has_single_bit(val);
}

unsigned bit_width32(uint32_t val)
{
    return stdc_bit_width(val);
}
