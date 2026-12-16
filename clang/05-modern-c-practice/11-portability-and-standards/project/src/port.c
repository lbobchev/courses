#include "port.h"

#include <assert.h>
#include <limits.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static_assert(CHAR_BIT == 8, "this library needs 8-bit bytes");

const char *port_std_name(long version)
{
    /* TODO(1): return "C23", "C17", "C11", "C99", "C95" or "C89".
       gcc 14 reports 202000L for -std=c23, so treat 202000L and above as C23. */
    (void)version;
    return "";
}

uint32_t port_load_le32(const unsigned char *p)
{
    /* TODO(2): build the value from the bytes with shifts, first byte is the least significant. */
    (void)p;
    return 0;
}

uint32_t port_load_be32(const unsigned char *p)
{
    /* TODO(2): same, first byte is the most significant. */
    (void)p;
    return 0;
}

void port_store_be32(unsigned char *p, uint32_t v)
{
    /* TODO(2): write the most significant byte first. */
    (void)p;
    (void)v;
}

bool port_host_is_little_endian(void)
{
    /* TODO(3): use PORT_ENDIAN_KNOWN and PORT_LITTLE_ENDIAN when set; else copy the bytes of 1u with memcpy. */
    return false;
}

uint32_t port_bswap32(uint32_t v)
{
    /* TODO(3): reverse the four bytes with shifts and masks. */
    return v;
}

static bool is_power_of_two(size_t x)
{
    return x != 0 && (x & (x - 1)) == 0;
}

size_t port_align_up(size_t value, size_t align)
{
    /* TODO(4): round value up to a multiple of align (a power of two).
       Return 0 if align is not a power of two or the result does not fit in size_t. */
    (void)is_power_of_two;
    (void)value;
    (void)align;
    return 0;
}

bool port_is_aligned(const void *p, size_t align)
{
    /* TODO(4): true if the address of p is a multiple of align; false if align is not a power of two. */
    (void)p;
    (void)align;
    return false;
}

#if PORT_WINDOWS
#include <malloc.h>

void *port_aligned_alloc(size_t align, size_t size)
{
    if (!is_power_of_two(align) || size == 0) {
        return NULL;
    }
    return _aligned_malloc(size, align);
}

void port_aligned_free(void *p)
{
    _aligned_free(p);
}
#else
void *port_aligned_alloc(size_t align, size_t size)
{
    /* TODO(5): return NULL for a bad align or size 0. Raise align to sizeof(void *) if smaller.
       aligned_alloc needs a size that is a multiple of align: round it up, and return NULL on overflow. */
    (void)align;
    (void)size;
    return NULL;
}

void port_aligned_free(void *p)
{
    free(p);
}
#endif

size_t port_features(char *buf, size_t cap)
{
    /* TODO(6): write "std=C23 atomics=1 threads=1 vla=1 complex=1 endian=little os=posix" with snprintf.
       Use port_std_name, the PORT_HAS_* macros, port_host_is_little_endian, PORT_WINDOWS and PORT_POSIX.
       Return the length the full text needs, like snprintf. */
    (void)buf;
    (void)cap;
    return 0;
}

static bool is_sep(char c)
{
    return c == '/' || c == '\\';
}

int port_path_join_sep(char *out, size_t cap, char sep, const char *a, const char *b)
{
    /* TODO(7): join a and b with exactly one sep. Skip leading '/' or '\\' of b when a is not empty.
       No sep if a or b is empty, or a already ends with '/' or '\\'.
       Return the length, or -1 (and out[0] = '\0' if cap > 0) when the result plus NUL does not fit. */
    (void)is_sep;
    (void)out;
    (void)cap;
    (void)sep;
    (void)a;
    (void)b;
    return -1;
}

int port_path_join(char *out, size_t cap, const char *a, const char *b)
{
    return port_path_join_sep(out, cap, PORT_PATH_SEP, a, b);
}

void port_counter_init(port_counter *c, long value)
{
#if PORT_HAS_ATOMICS
    atomic_init(&c->value, value);
#else
    c->value = value;
#endif
}

long port_counter_add(port_counter *c, long delta)
{
#if PORT_HAS_ATOMICS
    return atomic_fetch_add(&c->value, delta) + delta;
#else
    c->value += delta;
    return c->value;
#endif
}

long port_counter_get(port_counter *c)
{
#if PORT_HAS_ATOMICS
    return atomic_load(&c->value);
#else
    return c->value;
#endif
}
