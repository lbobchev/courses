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
        if (v->len == v->cap) {                                               \
            size_t new_cap = v->cap == 0 ? 4 : v->cap * 2;                    \
            size_t bytes;                                                     \
            if (ckd_mul(&bytes, new_cap, sizeof(T))) {                        \
                return false;                                                 \
            }                                                                 \
            T *grown = realloc(v->data, bytes);                               \
            if (grown == nullptr) {                                           \
                return false;                                                 \
            }                                                                 \
            v->data = grown;                                                  \
            v->cap = new_cap;                                                 \
        }                                                                     \
        v->data[v->len++] = x;                                                \
        return true;                                                          \
    }                                                                         \
    [[maybe_unused]] static inline bool NAME##_pop(NAME *v, T *out)                            \
    {                                                                         \
        if (v->len == 0) {                                                    \
            return false;                                                     \
        }                                                                     \
        *out = v->data[--v->len];                                             \
        return true;                                                          \
    }

#endif
