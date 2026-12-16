#include "report.h"

#include <stdio.h>

size_t counts_format(char *buf, size_t size, const counts *c, const char *label)
{
    int n = snprintf(buf, size, "%7zu %7zu %7zu %s", c->lines, c->words, c->bytes, label);
    return n < 0 ? 0 : (size_t)n;
}
