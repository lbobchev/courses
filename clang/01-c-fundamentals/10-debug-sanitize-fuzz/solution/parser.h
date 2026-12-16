#ifndef PARSER_H
#define PARSER_H

#include <stddef.h>
#include <stdint.h>

typedef struct {
    char *key;
    uint8_t *value;
    size_t value_len;
} kv_entry;

typedef struct {
    uint8_t version;
    size_t count;
    kv_entry *entries;
} kv_message;

typedef enum : unsigned char {
    KV_OK,
    KV_TRUNCATED,
    KV_BAD_MAGIC,
    KV_BAD_VERSION,
    KV_EMPTY_KEY,
    KV_TRAILING_DATA,
    KV_NO_MEMORY,
} kv_status;

[[nodiscard]] kv_status kv_parse(const uint8_t *data, size_t len, kv_message *out);
void kv_destroy(kv_message *message);
[[nodiscard]] const kv_entry *kv_find(const kv_message *message, const char *key);
const char *kv_status_text(kv_status status);

#endif
