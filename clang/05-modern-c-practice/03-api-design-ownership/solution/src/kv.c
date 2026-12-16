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

static void kv_autoclose(kv **p)
{
    kv_close(*p);
}

static char *dup_bytes(const char *src, size_t n)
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

static size_t find_index(const kv *store, const char *key)
{
    for (size_t i = 0; i < store->count; i++) {
        if (strcmp(store->items[i].key, key) == 0) {
            return i;
        }
    }
    return store->count;
}

static void entry_free(entry *e)
{
    free(e->key);
    free(e->value);
}

unsigned kv_version(void)
{
    return KV_VERSION_MAJOR * 100u + KV_VERSION_MINOR;
}

const char *kv_strerror(kv_status status)
{
    switch (status) {
    case KV_OK: return "ok";
    case KV_ERR_NOMEM: return "out of memory";
    case KV_ERR_NOTFOUND: return "key not found";
    case KV_ERR_INVALID: return "invalid argument";
    case KV_ERR_IO: return "i/o error";
    case KV_ERR_PARSE: return "parse error";
    }
    return "unknown error";
}

kv_status kv_open(kv **out)
{
    if (out == nullptr) {
        return KV_ERR_INVALID;
    }
    kv *store = calloc(1, sizeof *store);
    if (store == nullptr) {
        return KV_ERR_NOMEM;
    }
    *out = store;
    return KV_OK;
}

void kv_close(kv *store)
{
    if (store == nullptr) {
        return;
    }
    for (size_t i = 0; i < store->count; i++) {
        entry_free(&store->items[i]);
    }
    free(store->items);
    free(store);
}

kv_status kv_put(kv *store, const char *key, const void *value, size_t len)
{
    if (store == nullptr || key == nullptr || key[0] == '\0' ||
        (value == nullptr && len > 0)) {
        return KV_ERR_INVALID;
    }
    char *copy = dup_bytes(value, len);
    if (copy == nullptr) {
        return KV_ERR_NOMEM;
    }
    size_t at = find_index(store, key);
    if (at < store->count) {
        free(store->items[at].value);
        store->items[at].value = copy;
        store->items[at].len = len;
        return KV_OK;
    }
    char *key_copy = dup_bytes(key, strlen(key));
    if (key_copy == nullptr) {
        free(copy);
        return KV_ERR_NOMEM;
    }
    if (store->count == store->capacity) {
        size_t new_cap = store->capacity == 0 ? 8 : store->capacity * 2;
        entry *grown = realloc(store->items, new_cap * sizeof *grown);
        if (grown == nullptr) {
            free(copy);
            free(key_copy);
            return KV_ERR_NOMEM;
        }
        store->items = grown;
        store->capacity = new_cap;
    }
    store->items[store->count++] = (entry){key_copy, copy, len};
    return KV_OK;
}

kv_status kv_get(const kv *store, const char *key, const void **value, size_t *len)
{
    if (store == nullptr || key == nullptr || value == nullptr || len == nullptr) {
        return KV_ERR_INVALID;
    }
    size_t at = find_index(store, key);
    if (at == store->count) {
        return KV_ERR_NOTFOUND;
    }
    *value = store->items[at].value;
    *len = store->items[at].len;
    return KV_OK;
}

kv_status kv_delete(kv *store, const char *key)
{
    if (store == nullptr || key == nullptr) {
        return KV_ERR_INVALID;
    }
    size_t at = find_index(store, key);
    if (at == store->count) {
        return KV_ERR_NOTFOUND;
    }
    entry_free(&store->items[at]);
    memmove(&store->items[at], &store->items[at + 1],
            (store->count - at - 1) * sizeof store->items[0]);
    store->count--;
    return KV_OK;
}

size_t kv_count(const kv *store)
{
    return store == nullptr ? 0 : store->count;
}

kv_status kv_clone(const kv *src, kv **out)
{
    if (src == nullptr || out == nullptr) {
        return KV_ERR_INVALID;
    }
    [[gnu::cleanup(kv_autoclose)]] kv *copy = nullptr;
    kv_status st = kv_open(&copy);
    if (st != KV_OK) {
        return st;
    }
    for (size_t i = 0; i < src->count; i++) {
        st = kv_put(copy, src->items[i].key, src->items[i].value, src->items[i].len);
        if (st != KV_OK) {
            return st;
        }
    }
    *out = copy;
    copy = nullptr;
    return KV_OK;
}

kv_status kv_load_file(const char *path, kv **out)
{
    if (path == nullptr || out == nullptr) {
        return KV_ERR_INVALID;
    }
    *out = nullptr;
    kv_status st = KV_OK;
    kv *store = nullptr;
    FILE *f = fopen(path, "r");
    if (f == nullptr) {
        return KV_ERR_IO;
    }
    st = kv_open(&store);
    if (st != KV_OK) {
        goto done;
    }
    char line[1024];
    while (fgets(line, sizeof line, f) != nullptr) {
        size_t n = strlen(line);
        if (n > 0 && line[n - 1] == '\n') {
            line[--n] = '\0';
        } else if (!feof(f)) {
            st = KV_ERR_PARSE;
            goto done;
        }
        if (n == 0) {
            continue;
        }
        char *eq = strchr(line, '=');
        if (eq == nullptr || eq == line) {
            st = KV_ERR_PARSE;
            goto done;
        }
        *eq = '\0';
        st = kv_put(store, line, eq + 1, strlen(eq + 1));
        if (st != KV_OK) {
            goto done;
        }
    }
    if (ferror(f)) {
        st = KV_ERR_IO;
    }
done:
    fclose(f);
    if (st == KV_OK) {
        *out = store;
    } else {
        kv_close(store);
    }
    return st;
}

int kv_foreach(const kv *store, kv_visit_fn fn, void *user)
{
    if (store == nullptr || fn == nullptr) {
        return 0;
    }
    for (size_t i = 0; i < store->count; i++) {
        int rc = fn(store->items[i].key, store->items[i].value, store->items[i].len, user);
        if (rc != 0) {
            return rc;
        }
    }
    return 0;
}

kv_status kv_get_stats(const kv *store, kv_stats *out)
{
    if (store == nullptr || out == nullptr || out->struct_size == 0) {
        return KV_ERR_INVALID;
    }
    size_t bytes = 0;
    for (size_t i = 0; i < store->count; i++) {
        bytes += store->items[i].len;
    }
    kv_stats full = {
        .struct_size = sizeof full,
        .count = store->count,
        .value_bytes = bytes,
        .capacity = store->capacity,
    };
    size_t n = out->struct_size < sizeof full ? out->struct_size : sizeof full;
    size_t keep = out->struct_size;
    memcpy(out, &full, n);
    out->struct_size = keep;
    return KV_OK;
}
