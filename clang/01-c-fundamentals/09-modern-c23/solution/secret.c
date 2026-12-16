#include "secret.h"

#include <string.h>

#if defined(HAVE_MEMSET_EXPLICIT) && HAVE_MEMSET_EXPLICIT
void secret_wipe(void *data, size_t size)
{
    memset_explicit(data, 0, size);
}
#else
static void *(*const volatile memset_barrier)(void *, int, size_t) = memset;

void secret_wipe(void *data, size_t size)
{
    memset_barrier(data, 0, size);
}
#endif
