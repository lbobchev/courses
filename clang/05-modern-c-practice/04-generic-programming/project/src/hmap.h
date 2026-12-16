#ifndef HMAP_H
#define HMAP_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

typedef uint64_t (*hmap_hash_fn)(const void *key);
typedef bool (*hmap_eq_fn)(const void *a, const void *b);

typedef struct hmap hmap;

uint64_t fnv1a_64(const void *data, size_t len);

hmap *hmap_new(size_t key_size, size_t val_size, hmap_hash_fn hash, hmap_eq_fn eq);
void hmap_free(hmap *m);
bool hmap_put(hmap *m, const void *key, const void *val);
void *hmap_get(const hmap *m, const void *key);
bool hmap_remove(hmap *m, const void *key);
size_t hmap_len(const hmap *m);

/* TODO(10): HMAP_PUT(m, k, v) calls hmap_put with the addresses of compound literals
   made with typeof, so that k and v are evaluated once and can be rvalues. */
#define HMAP_PUT(m, k, v) (false)

/* TODO(10): HMAP_GET(m, V, k) gives a V * from hmap_get, with the same technique. */
#define HMAP_GET(m, V, k) ((V *)nullptr)

#endif
