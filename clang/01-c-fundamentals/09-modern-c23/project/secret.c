#include "secret.h"

#include <string.h>

/* TODO(7): Fill the buffer with zero bytes in a way the compiler cannot remove.
 * C23 has memset_explicit(data, 0, size) in <string.h>, but glibc 2.41 does not have it yet.
 * The Makefile defines HAVE_MEMSET_EXPLICIT=1 when your C library has it.
 * With HAVE_MEMSET_EXPLICIT use memset_explicit. Without it, call memset through a
 * volatile function pointer: static void *(*const volatile barrier)(void *, int, size_t) = memset; */
void secret_wipe(void *data, size_t size)
{
    (void)data;
    (void)size;
}
