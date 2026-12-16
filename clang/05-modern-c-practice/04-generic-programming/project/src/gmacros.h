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

/* TODO(2): MAX(a, b) picks a function with _Generic on the type of (a) + (b).
   Each argument is evaluated once. Use max_int ... max_double. */
#define MAX(a, b) ((a) > (b) ? (a) : (b))

/* TODO(2): ABS(x) picks abs_int, abs_long, abs_float, or abs_double with _Generic. */
#define ABS(x) (x)

/* TODO(3): SWAP(a, b) swaps two lvalues of one type. Use typeof and do { } while (0). */
#define SWAP(a, b) ((void)sizeof(a), (void)sizeof(b))

/* TODO(3): ARRAY_LEN(a) is the number of elements of an array. */
#define ARRAY_LEN(a) (sizeof(a) * 0)

/* TODO(4): TYPE_NAME(x) gives the name of the type of x as a string literal with _Generic.
   Needed names: char, signed char, unsigned char, short, int, unsigned, long, unsigned long,
   long long, float, double, bool, char *, const char *, void *, and "other" for the rest. */
#define TYPE_NAME(x) ((void)sizeof(x), "?")

/* TODO(5): ARG_COUNT(...) is the number of arguments, from 0 to 5. Use __VA_OPT__. */
#define ARG_COUNT(...) (-1)

/* TODO(7): container_of(ptr, type, member) gives the address of the enclosing struct. */
#define container_of(ptr, type, member) ((type *)(ptr))

#endif
