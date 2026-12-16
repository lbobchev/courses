#ifndef UTF8_H
#define UTF8_H

#include "sv.h"

#include <stdint.h>

typedef enum utf8_status {
    UTF8_OK,
    UTF8_END,
    UTF8_INVALID
} utf8_status;

utf8_status utf8_decode(sv s, size_t *pos, char32_t *cp);
bool utf8_valid(sv s);
size_t utf8_count(sv s);
size_t utf8_encode(char32_t cp, char out[static 4]);
size_t utf8_to_utf16(sv s, char16_t *out, size_t cap);
sv utf8_truncate(sv s, size_t max_bytes);

#endif
