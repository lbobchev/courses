#include "port.h"

#include <assert.h>
#include <limits.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static_assert(CHAR_BIT == 8, "this library needs 8-bit bytes");

const char *port_std_name(long version)
{
    if (version >= 202000L) {
        return "C23";
    }
    if (version >= 201710L) {
        return "C17";
    }
    if (version >= 201112L) {
        return "C11";
    }
    if (version >= 199901L) {
        return "C99";
    }
    if (version >= 199409L) {
        return "C95";
    }
    return "C89";
}

uint32_t port_load_le32(const unsigned char *p)
{
    return (uint32_t)p[0] | (uint32_t)p[1] << 8 | (uint32_t)p[2] << 16 | (uint32_t)p[3] << 24;
}

uint32_t port_load_be32(const unsigned char *p)
{
    return (uint32_t)p[3] | (uint32_t)p[2] << 8 | (uint32_t)p[1] << 16 | (uint32_t)p[0] << 24;
}

void port_store_be32(unsigned char *p, uint32_t v)
{
    p[0] = (unsigned char)(v >> 24);
    p[1] = (unsigned char)(v >> 16);
    p[2] = (unsigned char)(v >> 8);
    p[3] = (unsigned char)v;
}

bool port_host_is_little_endian(void)
{
#if PORT_ENDIAN_KNOWN
    return PORT_LITTLE_ENDIAN;
#else
    const uint32_t one = 1;
    unsigned char first;
    memcpy(&first, &one, 1);
    return first == 1;
#endif
}

uint32_t port_bswap32(uint32_t v)
{
    return (v >> 24) | ((v >> 8) & 0x0000FF00u) | ((v << 8) & 0x00FF0000u) | (v << 24);
}

static bool is_power_of_two(size_t x)
{
    return x != 0 && (x & (x - 1)) == 0;
}

size_t port_align_up(size_t value, size_t align)
{
    if (!is_power_of_two(align)) {
        return 0;
    }
    if (value > SIZE_MAX - (align - 1)) {
        return 0;
    }
    return (value + align - 1) & ~(align - 1);
}

bool port_is_aligned(const void *p, size_t align)
{
    return is_power_of_two(align) && ((uintptr_t)p & (align - 1)) == 0;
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
    if (!is_power_of_two(align) || size == 0) {
        return NULL;
    }
    if (align < sizeof(void *)) {
        align = sizeof(void *);
    }
    size_t rounded = port_align_up(size, align);
    if (rounded == 0) {
        return NULL;
    }
    return aligned_alloc(align, rounded);
}

void port_aligned_free(void *p)
{
    free(p);
}
#endif

size_t port_features(char *buf, size_t cap)
{
    const char *endian = port_host_is_little_endian() ? "little" : "big";
    const char *os = PORT_WINDOWS ? "windows" : (PORT_POSIX ? "posix" : "other");
    int n = snprintf(buf, cap, "std=%s atomics=%d threads=%d vla=%d complex=%d endian=%s os=%s",
                     port_std_name(PORT_STDC_VERSION), PORT_HAS_ATOMICS, PORT_HAS_THREADS,
                     PORT_HAS_VLA, PORT_HAS_COMPLEX, endian, os);
    return n < 0 ? 0 : (size_t)n;
}

static bool is_sep(char c)
{
    return c == '/' || c == '\\';
}

int port_path_join_sep(char *out, size_t cap, char sep, const char *a, const char *b)
{
    size_t alen = strlen(a);
    while (is_sep(*b) && alen > 0) {
        b++;
    }
    size_t blen = strlen(b);
    bool need_sep = alen > 0 && blen > 0 && !is_sep(a[alen - 1]);
    size_t total = alen + (need_sep ? 1 : 0) + blen;
    if (cap == 0) {
        return -1;
    }
    if (total >= cap) {
        out[0] = '\0';
        return -1;
    }
    memcpy(out, a, alen);
    if (need_sep) {
        out[alen] = sep;
    }
    memcpy(out + alen + (need_sep ? 1 : 0), b, blen + 1);
    return (int)total;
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
