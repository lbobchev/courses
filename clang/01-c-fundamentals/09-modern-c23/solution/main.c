#include "banner.h"
#include "bitutil.h"
#include "safeint.h"

#include <stdio.h>

int main(void)
{
    auto big = INT32_MAX;
    int32_t sum = 0;
    int_status status = safe_add_i32(big, 1, &sum);
    printf("INT32_MAX + 1: %s\n", int_status_text(status));

    uint32_t flags = 0b1011'0000;
    printf("bits set in %#x: %u\n", flags, bits_popcount(flags));

    uint32_t rounded = 0;
    if (bits_ceil_pow2(1'000'000, &rounded)) {
        printf("next power of two after 1'000'000: %u\n", rounded);
    }

    size_t length = 0;
    const unsigned char *text = banner_data(&length);
    printf("banner (%zu bytes, %s): %.*s", length, banner_is_embedded() ? "#embed" : "literal",
           (int)length, (const char *)text);
    return 0;
}
