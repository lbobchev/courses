#include "../crc32.h"

#include <stdio.h>
#include <string.h>

static int passed;
static int failed;

#define CHECK(cond)                                                    \
    do {                                                               \
        if (cond) {                                                    \
            passed++;                                                  \
        } else {                                                       \
            failed++;                                                  \
            printf("FAIL %s:%d: %s\n", __FILE__, __LINE__, #cond);     \
        }                                                              \
    } while (0)

static const uint8_t check_str[] = "123456789";

int main(void)
{
    crc32_init();
    CHECK(crc32_update(check_str, 9) == 0xCBF43926u);
    CHECK(crc32_update((const uint8_t *)"", 0) == 0u);
    CHECK(crc32_update((const uint8_t *)"a", 1) == 0xE8B7BE43u);

    CHECK(crc32_naive(check_str, 9) == 0xCBF43926u);
    CHECK(crc32_naive((const uint8_t *)"a", 1) == 0xE8B7BE43u);
    CHECK(crc32_naive(check_str, 9) == crc32_update(check_str, 9));

    CHECK(swap32(0x12345678u) == 0x78563412u);
    CHECK(swap32(0u) == 0u);
    CHECK(swap32(swap32(0xA1B2C3D4u)) == 0xA1B2C3D4u);

    CHECK(bit_count32(0u) == 0);
    CHECK(bit_count32(0xFFFFFFFFu) == 32);
    CHECK(bit_count32(0b1011'0000u) == 3);

    CHECK(is_power_of_two32(1u));
    CHECK(is_power_of_two32(0x80000000u));
    CHECK(!is_power_of_two32(0u));
    CHECK(!is_power_of_two32(12u));

    CHECK(bit_width32(0u) == 0);
    CHECK(bit_width32(1u) == 1);
    CHECK(bit_width32(255u) == 8);
    CHECK(bit_width32(256u) == 9);

    printf("%d passed, %d failed\n", passed, failed);
    return failed != 0;
}
