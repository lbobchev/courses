#include "parse.h"

#include <limits.h>
#include <stdbool.h>
#include <stdckdint.h>
#include <stdio.h>
#include <string.h>

int parse_sample_line(const char *line, int *channel, int *value)
{
    /* TODO(2): accept exactly "ch=<0..255>,val=<int>" followed only by white space or a newline.
       The value may start with '-'. Reject '+', spaces inside the text, empty numbers, trailing text,
       and out of range numbers (use ckd_mul and ckd_add). Return 0 and set both outputs, or -1 and
       change neither. Null pointers give -1. */
    (void)line;
    (void)channel;
    (void)value;
    return 0;
}

int format_sample_line(char *buf, size_t cap, int channel, int value)
{
    /* TODO(2): write "ch=%d,val=%d" with snprintf. Return the length, or -1 when it does not fit. */
    (void)buf;
    (void)cap;
    (void)channel;
    (void)value;
    return 0;
}
