#ifndef SV_H
#define SV_H

#include <stdbool.h>
#include <stddef.h>
#include <uchar.h>

#define SV_NPOS ((size_t)-1)

typedef struct sv {
    const char *data;
    size_t len;
} sv;

sv sv_make(const char *data, size_t len);
sv sv_from_cstr(const char *s);
sv sv_from_u8(const char8_t *s);
bool sv_eq(sv a, sv b);
bool sv_starts_with(sv s, sv prefix);
sv sv_substr(sv s, size_t pos, size_t len);
sv sv_trim(sv s);
size_t sv_find(sv haystack, sv needle);
sv sv_split_next(sv *rest, char delim);
char *sv_to_cstr(sv s);
bool copy_until(char *dst, size_t cap, const char *src, char stop);

#endif
