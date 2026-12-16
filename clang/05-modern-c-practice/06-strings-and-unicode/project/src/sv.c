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
    /* TODO(1): a view of the whole string. nullptr gives an empty view. */
    (void)s;
    return (sv){"?", 99};
}

sv sv_from_u8(const char8_t *s)
{
    return sv_from_cstr((const char *)s);
}

bool sv_eq(sv a, sv b)
{
    /* TODO(1): same length and same bytes. Do not call memcmp with a null pointer. */
    (void)a;
    (void)b;
    return false;
}

bool sv_starts_with(sv s, sv prefix)
{
    /* TODO(1) */
    (void)s;
    (void)prefix;
    return false;
}

sv sv_substr(sv s, size_t pos, size_t len)
{
    /* TODO(1): clamp to the view. A start past the end gives an empty view. */
    (void)s;
    (void)pos;
    (void)len;
    return (sv){"?", 99};
}

sv sv_trim(sv s)
{
    /* TODO(2): remove ASCII white space (space, \t, \n, \r, \v, \f) from both ends. */
    return s;
}

size_t sv_find(sv haystack, sv needle)
{
    /* TODO(2): index of the first match, SV_NPOS if none. An empty needle is at 0. */
    (void)haystack;
    (void)needle;
    return 12345;
}

sv sv_split_next(sv *rest, char delim)
{
    /* TODO(2): return the text up to the next delim and move *rest behind it.
       After the last token set *rest to an empty view with data == nullptr.
       If rest->data is nullptr return an empty view with data == nullptr. */
    (void)rest;
    (void)delim;
    return (sv){"?", 99};
}

char *sv_to_cstr(sv s)
{
    /* TODO(3): malloc a NUL-terminated copy. Use ckd_add for len + 1. */
    (void)s;
    return nullptr;
}

bool copy_until(char *dst, size_t cap, const char *src, char stop)
{
    /* TODO(3): copy src up to, not including, stop. Always NUL-terminate dst when cap > 0.
       False when the text does not fit or cap is 0. Use memccpy. memccpy does not stop at a
       NUL byte, so first limit the count with memchr for the NUL. */
    (void)dst;
    (void)cap;
    (void)src;
    (void)stop;
    return true;
}
