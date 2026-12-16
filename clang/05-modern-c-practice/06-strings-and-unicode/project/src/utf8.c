#include "utf8.h"

utf8_status utf8_decode(sv s, size_t *pos, char32_t *cp)
{
    /* TODO(4): decode one code point at *pos. UTF8_END at the end. UTF8_INVALID for:
       a lone continuation byte, bytes 0xC0 0xC1 0xF5..0xFF, a missing continuation byte,
       a truncated sequence, an overlong form, a surrogate (U+D800..U+DFFF), a value above U+10FFFF.
       On UTF8_INVALID advance *pos by exactly 1. On UTF8_OK store the value and advance by its length. */
    (void)s;
    (void)pos;
    (void)cp;
    return UTF8_INVALID;
}

bool utf8_valid(sv s)
{
    /* TODO(5): true when every byte belongs to a valid sequence. */
    (void)s;
    return true;
}

size_t utf8_count(sv s)
{
    /* TODO(5): number of code points, or SIZE_MAX when the text is not valid UTF-8. */
    (void)s;
    return 0;
}

size_t utf8_encode(char32_t cp, char out[static 4])
{
    /* TODO(6): write the UTF-8 bytes and return their count (1 to 4).
       Return 0 for a surrogate or a value above U+10FFFF. */
    (void)cp;
    (void)out;
    return 99;
}

size_t utf8_to_utf16(sv s, char16_t *out, size_t cap)
{
    /* TODO(7): convert to UTF-16 code units (surrogate pairs above U+FFFF). Return the unit count,
       or SIZE_MAX when the input is invalid or cap is too small. */
    (void)s;
    (void)out;
    (void)cap;
    return 99;
}

sv utf8_truncate(sv s, size_t max_bytes)
{
    /* TODO(8): the longest prefix with at most max_bytes bytes that does not cut a sequence. */
    (void)max_bytes;
    return s;
}
