#include "kv.h"

#include <stdio.h>
#include <stdlib.h>
#include <string.h>

typedef struct entry {
    char *key;
    void *value;
    size_t len;
} entry;

struct kv {
    entry *items;
    size_t count;
    size_t capacity;
};

[[maybe_unused]] static void kv_autoclose(kv **p)
{
    kv_close(*p);
}

[[maybe_unused]] static char *dup_bytes(const char *src, size_t n)
{
    char *p = malloc(n + 1);
    if (p == nullptr) {
        return nullptr;
    }
    if (n > 0) {
        memcpy(p, src, n);
    }
    p[n] = '\0';
    return p;
}

[[maybe_unused]] static size_t find_index(const kv *store, const char *key)
{
    for (size_t i = 0; i < store->count; i++) {
        if (strcmp(store->items[i].key, key) == 0) {
            return i;
        }
    }
    return store->count;
}

[[maybe_unused]] static void entry_free(entry *e)
{
    free(e->key);
    free(e->value);
}

unsigned kv_version(void)
{
    /* TODO(4): return KV_VERSION_MAJOR * 100 + KV_VERSION_MINOR. */
    return 0;
}

const char *kv_strerror(kv_status status)
{
    /* TODO(4): return the text for each status: "ok", "out of memory", "key not found",
       "invalid argument", "i/o error", "parse error". Any other value: "unknown error". */
    (void)status;
    return "";
}

kv_status kv_open(kv **out)
{
    /* TODO(1): allocate a zeroed store and give it to the caller. nullptr out is KV_ERR_INVALID. */
    (void)out;
    return KV_ERR_INVALID;
}

void kv_close(kv *store)
{
    /* TODO(1): free every entry, the item array, and the store. Accept nullptr. */
    (void)store;
}

kv_status kv_put(kv *store, const char *key, const void *value, size_t len)
{
    /* TODO(2): copy key and value. Replace the value of an existing key.
       Grow the array (start at 8, then double). Keep insertion order.
       On KV_ERR_NOMEM the store must stay unchanged. Bad arguments give KV_ERR_INVALID:
       null store or key, empty key, null value with len > 0. */
    (void)store;
    (void)key;
    (void)value;
    (void)len;
    return KV_ERR_INVALID;
}

kv_status kv_get(const kv *store, const char *key, const void **value, size_t *len)
{
    /* TODO(3): give a borrowed pointer to the stored bytes. KV_ERR_NOTFOUND for a missing key. */
    (void)store;
    (void)key;
    (void)value;
    (void)len;
    return KV_ERR_INVALID;
}

kv_status kv_delete(kv *store, const char *key)
{
    /* TODO(3): remove the entry and keep the order of the others. */
    (void)store;
    (void)key;
    return KV_ERR_INVALID;
}

size_t kv_count(const kv *store)
{
    /* TODO(3): number of entries; 0 for nullptr. */
    (void)store;
    return 999;
}

kv_status kv_clone(const kv *src, kv **out)
{
    /* TODO(6): deep copy. Use a variable with [[gnu::cleanup(kv_autoclose)]] so every
       error path frees the partial copy. Give ownership to *out only on success. */
    (void)src;
    (void)out;
    return KV_ERR_INVALID;
}

kv_status kv_load_file(const char *path, kv **out)
{
    /* TODO(5): read "key=value" lines. Skip empty lines. A line without '=', with an empty key,
       or longer than 1023 bytes is KV_ERR_PARSE. An unreadable file is KV_ERR_IO.
       Use one "done:" label with goto for all cleanup. *out is nullptr on any failure. */
    (void)path;
    (void)out;
    return KV_ERR_INVALID;
}

int kv_foreach(const kv *store, kv_visit_fn fn, void *user)
{
    /* TODO(7): call fn for each entry in insertion order. Stop at the first non-zero
       result and return it. Return 0 when all calls return 0. */
    (void)store;
    (void)fn;
    (void)user;
    return -1;
}

kv_status kv_get_stats(const kv *store, kv_stats *out)
{
    /* TODO(8): fill only the first out->struct_size bytes of *out, and keep out->struct_size.
       struct_size 0 is KV_ERR_INVALID. */
    (void)store;
    (void)out;
    return KV_ERR_INVALID;
}
