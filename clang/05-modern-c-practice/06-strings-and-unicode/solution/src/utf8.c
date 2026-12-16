#include "utf8.h"

utf8_status utf8_decode(sv s, size_t *pos, char32_t *cp)
{
    size_t i = *pos;
    if (i >= s.len) {
        return UTF8_END;
    }
    const unsigned char *d = (const unsigned char *)s.data;
    unsigned char b0 = d[i];
    size_t need;
    char32_t value;
    if (b0 < 0x80) {
        *cp = b0;
        *pos = i + 1;
        return UTF8_OK;
    } else if (b0 >= 0xC2 && b0 <= 0xDF) {
        need = 2;
        value = b0 & 0x1Fu;
    } else if (b0 >= 0xE0 && b0 <= 0xEF) {
        need = 3;
        value = b0 & 0x0Fu;
    } else if (b0 >= 0xF0 && b0 <= 0xF4) {
        need = 4;
        value = b0 & 0x07u;
    } else {
        *pos = i + 1;
        return UTF8_INVALID;
    }
    if (s.len - i < need) {
        *pos = i + 1;
        return UTF8_INVALID;
    }
    for (size_t k = 1; k < need; k++) {
        unsigned char b = d[i + k];
        if ((b & 0xC0u) != 0x80u) {
            *pos = i + 1;
            return UTF8_INVALID;
        }
        value = (value << 6) | (b & 0x3Fu);
    }
    bool overlong = (need == 3 && value < 0x800) || (need == 4 && value < 0x10000);
    bool surrogate = value >= 0xD800 && value <= 0xDFFF;
    if (overlong || surrogate || value > 0x10FFFF) {
        *pos = i + 1;
        return UTF8_INVALID;
    }
    *cp = value;
    *pos = i + need;
    return UTF8_OK;
}

bool utf8_valid(sv s)
{
    size_t pos = 0;
    char32_t cp;
    utf8_status st;
    while ((st = utf8_decode(s, &pos, &cp)) == UTF8_OK) {
    }
    return st == UTF8_END;
}

size_t utf8_count(sv s)
{
    size_t pos = 0;
    size_t n = 0;
    char32_t cp;
    utf8_status st;
    while ((st = utf8_decode(s, &pos, &cp)) == UTF8_OK) {
        n++;
    }
    return st == UTF8_END ? n : SIZE_MAX;
}

size_t utf8_encode(char32_t cp, char out[static 4])
{
    if (cp < 0x80) {
        out[0] = (char)cp;
        return 1;
    }
    if (cp < 0x800) {
        out[0] = (char)(0xC0 | (cp >> 6));
        out[1] = (char)(0x80 | (cp & 0x3F));
        return 2;
    }
    if (cp >= 0xD800 && cp <= 0xDFFF) {
        return 0;
    }
    if (cp < 0x10000) {
        out[0] = (char)(0xE0 | (cp >> 12));
        out[1] = (char)(0x80 | ((cp >> 6) & 0x3F));
        out[2] = (char)(0x80 | (cp & 0x3F));
        return 3;
    }
    if (cp <= 0x10FFFF) {
        out[0] = (char)(0xF0 | (cp >> 18));
        out[1] = (char)(0x80 | ((cp >> 12) & 0x3F));
        out[2] = (char)(0x80 | ((cp >> 6) & 0x3F));
        out[3] = (char)(0x80 | (cp & 0x3F));
        return 4;
    }
    return 0;
}

size_t utf8_to_utf16(sv s, char16_t *out, size_t cap)
{
    size_t pos = 0;
    size_t n = 0;
    char32_t cp;
    utf8_status st;
    while ((st = utf8_decode(s, &pos, &cp)) == UTF8_OK) {
        size_t units = cp >= 0x10000 ? 2 : 1;
        if (cap - n < units) {
            return SIZE_MAX;
        }
        if (units == 1) {
            out[n++] = (char16_t)cp;
        } else {
            char32_t v = cp - 0x10000;
            out[n++] = (char16_t)(0xD800 + (v >> 10));
            out[n++] = (char16_t)(0xDC00 + (v & 0x3FF));
        }
    }
    return st == UTF8_END ? n : SIZE_MAX;
}

sv utf8_truncate(sv s, size_t max_bytes)
{
    if (s.len <= max_bytes) {
        return s;
    }
    size_t cut = max_bytes;
    while (cut > 0 && ((unsigned char)s.data[cut] & 0xC0u) == 0x80u) {
        cut--;
    }
    return (sv){s.data, cut};
}
