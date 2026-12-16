#include "sv.h"

#include <stdckdint.h>
#include <stdlib.h>
#include <string.h>

sv sv_make(const char *data, size_t len)
{
    return (sv){data, len};
}

sv sv_from_cstr(const char *s)
{
    return s == nullptr ? (sv){} : (sv){s, strlen(s)};
}

sv sv_from_u8(const char8_t *s)
{
    return sv_from_cstr((const char *)s);
}

bool sv_eq(sv a, sv b)
{
    return a.len == b.len && (a.len == 0 || memcmp(a.data, b.data, a.len) == 0);
}

bool sv_starts_with(sv s, sv prefix)
{
    return s.len >= prefix.len && (prefix.len == 0 || memcmp(s.data, prefix.data, prefix.len) == 0);
}

sv sv_substr(sv s, size_t pos, size_t len)
{
    if (pos >= s.len) {
        return (sv){s.data + s.len, 0};
    }
    size_t avail = s.len - pos;
    return (sv){s.data + pos, len < avail ? len : avail};
}

static bool is_space(char c)
{
    return c == ' ' || c == '\t' || c == '\n' || c == '\r' || c == '\v' || c == '\f';
}

sv sv_trim(sv s)
{
    while (s.len > 0 && is_space(s.data[0])) {
        s.data++;
        s.len--;
    }
    while (s.len > 0 && is_space(s.data[s.len - 1])) {
        s.len--;
    }
    return s;
}

size_t sv_find(sv haystack, sv needle)
{
    if (needle.len == 0) {
        return 0;
    }
    if (needle.len > haystack.len) {
        return SV_NPOS;
    }
    for (size_t i = 0; i + needle.len <= haystack.len; i++) {
        if (memcmp(haystack.data + i, needle.data, needle.len) == 0) {
            return i;
        }
    }
    return SV_NPOS;
}

sv sv_split_next(sv *rest, char delim)
{
    if (rest->data == nullptr) {
        return (sv){};
    }
    const char *hit = rest->len == 0 ? nullptr : memchr(rest->data, delim, rest->len);
    sv token = {rest->data, hit == nullptr ? rest->len : (size_t)(hit - rest->data)};
    if (hit == nullptr) {
        *rest = (sv){};
    } else {
        rest->data = hit + 1;
        rest->len -= token.len + 1;
    }
    return token;
}

char *sv_to_cstr(sv s)
{
    size_t bytes;
    if (ckd_add(&bytes, s.len, (size_t)1)) {
        return nullptr;
    }
    char *p = malloc(bytes);
    if (p == nullptr) {
        return nullptr;
    }
    if (s.len > 0) {
        memcpy(p, s.data, s.len);
    }
    p[s.len] = '\0';
    return p;
}

bool copy_until(char *dst, size_t cap, const char *src, char stop)
{
    if (cap == 0) {
        return false;
    }
    const char *nul = memchr(src, '\0', cap - 1);
    size_t n = nul != nullptr ? (size_t)(nul - src) : cap - 1;
    char *end = memccpy(dst, src, (unsigned char)stop, n);
    if (end != nullptr) {
        end[-1] = '\0';
        return true;
    }
    dst[n] = '\0';
    return src[n] == '\0';
}
