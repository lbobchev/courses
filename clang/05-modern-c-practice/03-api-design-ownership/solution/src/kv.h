#ifndef KV_H
#define KV_H

#include <stddef.h>

#define KV_VERSION_MAJOR 1
#define KV_VERSION_MINOR 0

#if defined(KV_BUILD_SHARED) && defined(__GNUC__)
#define KV_API __attribute__((visibility("default")))
#else
#define KV_API
#endif

typedef struct kv kv;

typedef enum kv_status {
    KV_OK = 0,
    KV_ERR_NOMEM,
    KV_ERR_NOTFOUND,
    KV_ERR_INVALID,
    KV_ERR_IO,
    KV_ERR_PARSE
} kv_status;

typedef struct kv_stats {
    size_t struct_size;
    size_t count;
    size_t value_bytes;
    size_t capacity;
} kv_stats;

typedef int (*kv_visit_fn)(const char *key, const void *value, size_t len, void *user);

KV_API unsigned kv_version(void);
KV_API const char *kv_strerror(kv_status status);

[[nodiscard]] KV_API kv_status kv_open(kv **out);
KV_API void kv_close(kv *store);

[[nodiscard]] KV_API kv_status kv_put(kv *store, const char *key, const void *value, size_t len);
[[nodiscard]] KV_API kv_status kv_get(const kv *store, const char *key,
                                      const void **value, size_t *len);
[[nodiscard]] KV_API kv_status kv_delete(kv *store, const char *key);
KV_API size_t kv_count(const kv *store);

[[nodiscard]] KV_API kv_status kv_clone(const kv *src, kv **out);
[[nodiscard]] KV_API kv_status kv_load_file(const char *path, kv **out);
KV_API int kv_foreach(const kv *store, kv_visit_fn fn, void *user);
[[nodiscard]] KV_API kv_status kv_get_stats(const kv *store, kv_stats *out);

#endif
