#include "crc32.h"

#include <inttypes.h>
#include <stdio.h>

int main(void)
{
    crc32_init();

    const uint8_t test[] = "123456789";
    constexpr uint32_t expected = 0xCBF43926u;
    uint32_t crc_table = crc32_update(test, sizeof test - 1);
    uint32_t crc_naive = crc32_naive(test, sizeof test - 1);

    printf("CRC-32 (table) of \"123456789\" = 0x%08" PRIX32 "\n", crc_table);
    printf("CRC-32 (naive) of \"123456789\" = 0x%08" PRIX32 "\n", crc_naive);
    printf("Expected                       = 0x%08" PRIX32 "\n", expected);
    puts(crc_table == expected && crc_naive == expected ? "PASS" : "FAIL");

    uint32_t val = 0x12345678u;
    printf("swap32: 0x%08" PRIX32 " -> 0x%08" PRIX32 "\n", val, swap32(val));
    return 0;
}
