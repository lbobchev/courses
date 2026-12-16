#include "strutil.h"

#include <ctype.h>
#include <errno.h>
#include <limits.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

/* TODO(1): Copy src into dst (size dstsize). Write at most dstsize - 1 characters and always
 * end with '\0' when dstsize > 0. Write nothing when dstsize is 0.
 * Return strlen(src), so the caller can see truncation (result >= dstsize). */
size_t sstr_copy(char *dst, size_t dstsize, const char *src)
{
    (void)dst;
    (void)dstsize;
    (void)src;
    return 0;
}

/* TODO(2): Append src to the string in dst (size dstsize). Never write past dstsize bytes.
 * Always end with '\0' when dst holds a terminated string.
 * Return the length the result would have (strlen(dst) + strlen(src)).
 * If dst has no '\0' within dstsize bytes, change nothing and return dstsize + strlen(src). */
size_t sstr_cat(char *dst, size_t dstsize, const char *src)
{
    (void)dst;
    (void)dstsize;
    (void)src;
    return 0;
}

/* TODO(3): Convert s to an int with strtol. Return false for nullptr, "", leading white space,
 * trailing characters, and values outside the range of int. Keep *out unchanged on failure. */
bool parse_int(const char *s, int *out)
{
    (void)s;
    (void)out;
    return false;
}

/* TODO(4): Remove white space at both ends of s, in place. Return the new length.
 * Use isspace with a cast to unsigned char. Use memmove, not memcpy. */
size_t str_trim(char *s)
{
    (void)s;
    return 0;
}

/* TODO(5): This function is wrong. It treats the message as a format string.
 * Write "[LEVEL] message" into out with snprintf. The message must be printed as plain text.
 * Return what snprintf returns. */
int log_format(char *out, size_t size, const char *level, const char *message)
{
    (void)level;
    return snprintf(out, size, message);
}
