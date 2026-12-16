#include "parse.h"

#include <limits.h>
#include <stdbool.h>
#include <stdckdint.h>
#include <stdio.h>
#include <string.h>

static bool read_number(const char **pp, bool allow_negative, long long lo, long long hi,
                        long long *out)
{
    const char *p = *pp;
    bool negative = false;
    if (allow_negative && *p == '-') {
        negative = true;
        p++;
    }
    if (*p < '0' || *p > '9') {
        return false;
    }
    long long magnitude = 0;
    for (; *p >= '0' && *p <= '9'; p++) {
        if (ckd_mul(&magnitude, magnitude, 10LL) || ckd_add(&magnitude, magnitude, (long long)(*p - '0'))) {
            return false;
        }
    }
    long long value = negative ? -magnitude : magnitude;
    if (value < lo || value > hi) {
        return false;
    }
    *pp = p;
    *out = value;
    return true;
}

static bool expect(const char **pp, const char *text)
{
    size_t n = strlen(text);
    if (strncmp(*pp, text, n) != 0) {
        return false;
    }
    *pp += n;
    return true;
}

int parse_sample_line(const char *line, int *channel, int *value)
{
    if (line == nullptr || channel == nullptr || value == nullptr) {
        return -1;
    }
    const char *p = line;
    long long ch;
    long long v;
    if (!expect(&p, "ch=") || !read_number(&p, false, 0, 255, &ch) || !expect(&p, ",val=") ||
        !read_number(&p, true, INT_MIN, INT_MAX, &v)) {
        return -1;
    }
    while (*p == ' ' || *p == '\t' || *p == '\n' || *p == '\r') {
        p++;
    }
    if (*p != '\0') {
        return -1;
    }
    *channel = (int)ch;
    *value = (int)v;
    return 0;
}

int format_sample_line(char *buf, size_t cap, int channel, int value)
{
    int n = snprintf(buf, cap, "ch=%d,val=%d", channel, value);
    return (n < 0 || (size_t)n >= cap) ? -1 : n;
}
