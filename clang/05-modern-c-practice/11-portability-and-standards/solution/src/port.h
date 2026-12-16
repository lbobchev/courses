#ifndef PORT_H
#define PORT_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#ifndef __STDC_VERSION__
#define PORT_STDC_VERSION 199409L
#else
#define PORT_STDC_VERSION __STDC_VERSION__
#endif

#if defined(_WIN32)
#define PORT_WINDOWS 1
#define PORT_POSIX 0
#define PORT_PATH_SEP '\\'
#elif defined(__unix__) || defined(__APPLE__)
#define PORT_WINDOWS 0
#define PORT_POSIX 1
#define PORT_PATH_SEP '/'
#else
#define PORT_WINDOWS 0
#define PORT_POSIX 0
#define PORT_PATH_SEP '/'
#endif

#if defined(__STDC_NO_ATOMICS__) || PORT_STDC_VERSION < 201112L
#define PORT_HAS_ATOMICS 0
#else
#define PORT_HAS_ATOMICS 1
#endif

#if defined(__STDC_NO_THREADS__) || PORT_STDC_VERSION < 201112L
#define PORT_HAS_THREADS 0
#elif defined(__has_include)
#if __has_include(<threads.h>)
#define PORT_HAS_THREADS 1
#else
#define PORT_HAS_THREADS 0
#endif
#else
#define PORT_HAS_THREADS 0
#endif

#if defined(__STDC_NO_VLA__) || PORT_STDC_VERSION < 199901L
#define PORT_HAS_VLA 0
#else
#define PORT_HAS_VLA 1
#endif

#if defined(__STDC_NO_COMPLEX__) || PORT_STDC_VERSION < 199901L
#define PORT_HAS_COMPLEX 0
#else
#define PORT_HAS_COMPLEX 1
#endif

#if defined(__BYTE_ORDER__) && defined(__ORDER_LITTLE_ENDIAN__) && defined(__ORDER_BIG_ENDIAN__)
#if __BYTE_ORDER__ == __ORDER_LITTLE_ENDIAN__
#define PORT_ENDIAN_KNOWN 1
#define PORT_LITTLE_ENDIAN 1
#elif __BYTE_ORDER__ == __ORDER_BIG_ENDIAN__
#define PORT_ENDIAN_KNOWN 1
#define PORT_LITTLE_ENDIAN 0
#endif
#endif
#ifndef PORT_ENDIAN_KNOWN
#define PORT_ENDIAN_KNOWN 0
#endif

#if defined(__has_c_attribute) && PORT_STDC_VERSION >= 202000L
#if __has_c_attribute(nodiscard)
#define PORT_NODISCARD [[nodiscard]]
#endif
#endif
#ifndef PORT_NODISCARD
#if defined(__GNUC__)
#define PORT_NODISCARD __attribute__((warn_unused_result))
#else
#define PORT_NODISCARD
#endif
#endif

const char *port_std_name(long version);

uint32_t port_load_le32(const unsigned char *p);
uint32_t port_load_be32(const unsigned char *p);
void port_store_be32(unsigned char *p, uint32_t v);
bool port_host_is_little_endian(void);
uint32_t port_bswap32(uint32_t v);

size_t port_align_up(size_t value, size_t align);
bool port_is_aligned(const void *p, size_t align);
PORT_NODISCARD void *port_aligned_alloc(size_t align, size_t size);
void port_aligned_free(void *p);

size_t port_features(char *buf, size_t cap);

int port_path_join_sep(char *out, size_t cap, char sep, const char *a, const char *b);
int port_path_join(char *out, size_t cap, const char *a, const char *b);

#if PORT_HAS_ATOMICS
#include <stdatomic.h>
typedef struct {
    _Atomic long value;
} port_counter;
#else
typedef struct {
    volatile long value;
} port_counter;
#endif

void port_counter_init(port_counter *c, long value);
long port_counter_add(port_counter *c, long delta);
long port_counter_get(port_counter *c);

#endif
