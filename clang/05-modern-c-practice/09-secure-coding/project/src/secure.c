#include "secure.h"

#include <string.h>

void secure_zero(void *p, size_t n)
{
    /* TODO(8): wipe n bytes so that the compiler cannot remove the write.
       Use memset_explicit when HAVE_MEMSET_EXPLICIT is defined, else a loop through a volatile pointer. */
    (void)p;
    (void)n;
}
