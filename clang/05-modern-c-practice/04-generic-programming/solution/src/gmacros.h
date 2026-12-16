#ifndef GMACROS_H
#define GMACROS_H

#include <math.h>
#include <stddef.h>
#include <stdlib.h>

static inline int max_int(int a, int b) { return a > b ? a : b; }
static inline unsigned max_uint(unsigned a, unsigned b) { return a > b ? a : b; }
static inline long max_long(long a, long b) { return a > b ? a : b; }
static inline unsigned long max_ulong(unsigned long a, unsigned long b) { return a > b ? a : b; }
static inline long long max_llong(long long a, long long b) { return a > b ? a : b; }
static inline double max_double(double a, double b) { return a > b ? a : b; }
static inline float max_float(float a, float b) { return a > b ? a : b; }

static inline int abs_int(int a) { return a < 0 ? -a : a; }
static inline long abs_long(long a) { return a < 0 ? -a : a; }
static inline double abs_double(double a) { return fabs(a); }
static inline float abs_float(float a) { return fabsf(a); }

#define MAX(a, b)                                                             \
    _Generic((a) + (b),                                                       \
        int: max_int,                                                         \
        unsigned: max_uint,                                                   \
        long: max_long,                                                       \
        unsigned long: max_ulong,                                             \
        long long: max_llong,                                                 \
        float: max_float,                                                     \
        double: max_double)((a), (b))

#define ABS(x)                                                                \
    _Generic((x),                                                             \
        int: abs_int,                                                         \
        long: abs_long,                                                       \
        float: abs_float,                                                     \
        double: abs_double)(x)

#define SWAP(a, b)                                                            \
    do {                                                                      \
        typeof(a) swap_tmp_ = (a);                                            \
        (a) = (b);                                                            \
        (b) = swap_tmp_;                                                      \
    } while (0)

#define ARRAY_LEN(a) (sizeof(a) / sizeof((a)[0]))

#define TYPE_NAME(x)                                                          \
    _Generic((x),                                                             \
        char: "char",                                                         \
        signed char: "signed char",                                           \
        unsigned char: "unsigned char",                                       \
        short: "short",                                                       \
        int: "int",                                                           \
        unsigned: "unsigned",                                                 \
        long: "long",                                                         \
        unsigned long: "unsigned long",                                       \
        long long: "long long",                                               \
        float: "float",                                                       \
        double: "double",                                                     \
        bool: "bool",                                                         \
        char *: "char *",                                                     \
        const char *: "const char *",                                         \
        void *: "void *",                                                     \
        default: "other")

#define ARG_COUNT(...) ARG_COUNT_(__VA_ARGS__ __VA_OPT__(,) 5, 4, 3, 2, 1, 0)
#define ARG_COUNT_(a, b, c, d, e, n, ...) n

#define container_of(ptr, type, member) \
    ((type *)((char *)(ptr) - offsetof(type, member)))

#endif
