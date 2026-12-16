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
    const unsigned char *p = data;
    uint64_t h = UINT64_C(14695981039346656037);
    for (size_t i = 0; i < len; i++) {
        h ^= p[i];
        h *= UINT64_C(1099511628211);
    }
    return h;
}

hmap *hmap_new(size_t key_size, size_t val_size, hmap_hash_fn hash, hmap_eq_fn eq)
{
    if (key_size == 0 || hash == nullptr || eq == nullptr) {
        return nullptr;
    }
    hmap *m = calloc(1, sizeof *m);
    if (m == nullptr) {
        return nullptr;
    }
    m->nbuckets = 16;
    m->buckets = calloc(m->nbuckets, sizeof *m->buckets);
    if (m->buckets == nullptr) {
        free(m);
        return nullptr;
    }
    m->key_size = key_size;
    m->val_off = (key_size + alignof(max_align_t) - 1) / alignof(max_align_t) * alignof(max_align_t);
    m->val_size = val_size;
    m->hash = hash;
    m->eq = eq;
    return m;
}

void hmap_free(hmap *m)
{
    if (m == nullptr) {
        return;
    }
    for (size_t i = 0; i < m->nbuckets; i++) {
        node *n = m->buckets[i];
        while (n != nullptr) {
            node *next = n->next;
            free(n);
            n = next;
        }
    }
    free(m->buckets);
    free(m);
}

static node **find_link(const hmap *m, const void *key, uint64_t h)
{
    node **link = &m->buckets[h % m->nbuckets];
    while (*link != nullptr) {
        if ((*link)->hash == h && m->eq((*link)->payload, key)) {
            return link;
        }
        link = &(*link)->next;
    }
    return link;
}

static bool grow(hmap *m)
{
    size_t new_n = m->nbuckets * 2;
    node **fresh = calloc(new_n, sizeof *fresh);
    if (fresh == nullptr) {
        return false;
    }
    for (size_t i = 0; i < m->nbuckets; i++) {
        node *n = m->buckets[i];
        while (n != nullptr) {
            node *next = n->next;
            size_t at = n->hash % new_n;
            n->next = fresh[at];
            fresh[at] = n;
            n = next;
        }
    }
    free(m->buckets);
    m->buckets = fresh;
    m->nbuckets = new_n;
    return true;
}

bool hmap_put(hmap *m, const void *key, const void *val)
{
    uint64_t h = m->hash(key);
    node **link = find_link(m, key, h);
    if (*link != nullptr) {
        memcpy((*link)->payload + m->val_off, val, m->val_size);
        return true;
    }
    if (m->len >= m->nbuckets * 3 / 4 && !grow(m)) {
        return false;
    }
    node *n = malloc(sizeof *n + m->val_off + m->val_size);
    if (n == nullptr) {
        return false;
    }
    n->hash = h;
    memcpy(n->payload, key, m->key_size);
    memcpy(n->payload + m->val_off, val, m->val_size);
    size_t at = h % m->nbuckets;
    n->next = m->buckets[at];
    m->buckets[at] = n;
    m->len++;
    return true;
}

void *hmap_get(const hmap *m, const void *key)
{
    node **link = find_link(m, key, m->hash(key));
    return *link == nullptr ? nullptr : (*link)->payload + m->val_off;
}

bool hmap_remove(hmap *m, const void *key)
{
    node **link = find_link(m, key, m->hash(key));
    if (*link == nullptr) {
        return false;
    }
    node *dead = *link;
    *link = dead->next;
    free(dead);
    m->len--;
    return true;
}

size_t hmap_len(const hmap *m)
{
    return m->len;
}
