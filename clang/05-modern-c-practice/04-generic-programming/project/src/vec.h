#ifndef VEC_H
#define VEC_H

#include <stdbool.h>
#include <stddef.h>
#include <stdckdint.h>
#include <stdlib.h>

#define VEC_DEFINE(T, NAME)                                                   \
    typedef struct {                                                          \
        T *data;                                                              \
        size_t len;                                                           \
        size_t cap;                                                           \
    } NAME;                                                                   \
    [[maybe_unused]] static inline void NAME##_init(NAME *v)                                   \
    {                                                                         \
        *v = (NAME){};                                                        \
    }                                                                         \
    [[maybe_unused]] static inline void NAME##_free(NAME *v)                                   \
    {                                                                         \
        free(v->data);                                                        \
        *v = (NAME){};                                                        \
    }                                                                         \
    [[maybe_unused]] static inline T *NAME##_at(NAME *v, size_t i)                             \
    {                                                                         \
        return i < v->len ? &v->data[i] : nullptr;                            \
    }                                                                         \
    [[maybe_unused]] static inline bool NAME##_push(NAME *v, T x)                              \
    {                                                                         \
        /* TODO(1): grow the array (4, then double) with realloc and ckd_mul, then append x. */ \
        (void)v;                                                              \
        (void)x;                                                              \
        return false;                                                         \
    }                                                                         \
    [[maybe_unused]] static inline bool NAME##_pop(NAME *v, T *out)                            \
    {                                                                         \
        /* TODO(1): remove the last element into *out. False when empty. */   \
        (void)v;                                                              \
        (void)out;                                                            \
        return false;                                                         \
    }

#endif
