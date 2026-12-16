#ifndef INTERNAL_H
#define INTERNAL_H

#include <stdbool.h>

static inline bool wc_is_space(unsigned char c)
{
    return c == ' ' || (c >= '\t' && c <= '\r');
}

#endif
