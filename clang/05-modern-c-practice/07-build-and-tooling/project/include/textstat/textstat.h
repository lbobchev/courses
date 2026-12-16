#ifndef TEXTSTAT_H
#define TEXTSTAT_H

#include <stddef.h>

#if defined(TS_BUILD_SHARED) && defined(__GNUC__)
#define TS_API __attribute__((visibility("default")))
#else
#define TS_API
#endif

typedef struct ts_stats {
    size_t lines;
    size_t words;
    size_t bytes;
} ts_stats;

TS_API ts_stats ts_count(const char *data, size_t len);
TS_API const char *ts_version(void);

#endif
