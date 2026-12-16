#include "hmap.h"

#include <stdalign.h>
#include <stdlib.h>
#include <string.h>

typedef struct node {
    struct node *next;
    uint64_t hash;
    alignas(max_align_t) unsigned char payload[];
} node;

struct hmap {
    node **buckets;
    size_t nbuckets;
    size_t len;
    size_t key_size;
    size_t val_off;
    size_t val_size;
    hmap_hash_fn hash;
    hmap_eq_fn eq;
};

uint64_t fnv1a_64(const void *data, size_t len)
{
    /* TODO(8): FNV-1a, 64 bit. Start 14695981039346656037, then for each byte: xor, multiply by 1099511628211. */
    (void)data;
    (void)len;
    return 0;
}

hmap *hmap_new(size_t key_size, size_t val_size, hmap_hash_fn hash, hmap_eq_fn eq)
{
    /* TODO(9): allocate the map with 16 buckets. A zero key_size or a null function gives nullptr.
       A node holds the key bytes, then the value bytes at val_off (the key size rounded up to alignof(max_align_t)), in payload[]. */
    (void)key_size;
    (void)val_size;
    (void)hash;
    (void)eq;
    return nullptr;
}

void hmap_free(hmap *m)
{
    /* TODO(9): free every node, the bucket array, and the map. Accept nullptr. */
    (void)m;
}

bool hmap_put(hmap *m, const void *key, const void *val)
{
    /* TODO(9): copy key and value into a node. Replace the value of an existing key.
       Double the bucket count when len reaches 3/4 of it. */
    (void)m;
    (void)key;
    (void)val;
    return false;
}

void *hmap_get(const hmap *m, const void *key)
{
    /* TODO(9): pointer to the stored value, or nullptr. */
    (void)m;
    (void)key;
    return nullptr;
}

bool hmap_remove(hmap *m, const void *key)
{
    /* TODO(9): unlink and free the node. False when the key is missing. */
    (void)m;
    (void)key;
    return false;
}

size_t hmap_len(const hmap *m)
{
    /* TODO(9) */
    (void)m;
    return 99;
}
