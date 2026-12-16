#include "strutil.h"

#include <ctype.h>
#include <errno.h>
#include <limits.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

size_t sstr_copy(char *dst, size_t dstsize, const char *src)
{
    size_t srclen = strlen(src);
    if (dstsize > 0) {
        size_t n = srclen < dstsize - 1 ? srclen : dstsize - 1;
        memcpy(dst, src, n);
        dst[n] = '\0';
    }
    return srclen;
}

size_t sstr_cat(char *dst, size_t dstsize, const char *src)
{
    size_t dstlen = 0;
    while (dstlen < dstsize && dst[dstlen] != '\0') {
        dstlen++;
    }
    size_t srclen = strlen(src);
    if (dstlen == dstsize) {
        return dstsize + srclen;
    }
    size_t room = dstsize - dstlen - 1;
    size_t n = srclen < room ? srclen : room;
    memcpy(dst + dstlen, src, n);
    dst[dstlen + n] = '\0';
    return dstlen + srclen;
}

bool parse_int(const char *s, int *out)
{
    if (s == nullptr || *s == '\0' || isspace((unsigned char)*s)) {
        return false;
    }
    char *end = nullptr;
    errno = 0;
    long value = strtol(s, &end, 10);
    if (errno != 0 || *end != '\0' || value < INT_MIN || value > INT_MAX) {
        return false;
    }
    *out = (int)value;
    return true;
}

size_t str_trim(char *s)
{
    char *first = s;
    while (*first != '\0' && isspace((unsigned char)*first)) {
        first++;
    }
    size_t len = strlen(first);
    while (len > 0 && isspace((unsigned char)first[len - 1])) {
        len--;
    }
    memmove(s, first, len);
    s[len] = '\0';
    return len;
}

int log_format(char *out, size_t size, const char *level, const char *message)
{
    return snprintf(out, size, "[%s] %s", level, message);
}
