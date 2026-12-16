#ifndef STRUTIL_H
#define STRUTIL_H

#include <stdbool.h>
#include <stddef.h>

size_t sstr_copy(char *dst, size_t dstsize, const char *src);
size_t sstr_cat(char *dst, size_t dstsize, const char *src);
[[nodiscard]] bool parse_int(const char *s, int *out);
size_t str_trim(char *s);
int log_format(char *out, size_t size, const char *level, const char *message);

#endif
