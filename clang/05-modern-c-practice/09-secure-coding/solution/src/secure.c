#include "secure.h"

#include <string.h>

void secure_zero(void *p, size_t n)
{
#ifdef HAVE_MEMSET_EXPLICIT
    memset_explicit(p, 0, n);
#else
    volatile unsigned char *v = p;
    while (n-- > 0) {
        *v++ = 0;
    }
#endif
}
