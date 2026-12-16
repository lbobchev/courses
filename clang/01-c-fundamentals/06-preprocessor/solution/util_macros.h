#ifndef UTIL_MACROS_H
#define UTIL_MACROS_H

#define ARRAY_LEN(a) (sizeof(a) / sizeof((a)[0]))

#define STR_(x) #x
#define STR(x) STR_(x)

#define CONCAT_(a, b) a##b
#define CONCAT(a, b) CONCAT_(a, b)

#define SWAP(a, b)         \
    do {                   \
        typeof(a) swap_tmp_ = (a); \
        (a) = (b);         \
        (b) = swap_tmp_;   \
    } while (0)

#define MAX(a, b) ((a) > (b) ? (a) : (b))

#define BIT(n) (1ull << (n))

#endif
