#include "parser.h"

#include <stdlib.h>
#include <string.h>

constexpr uint8_t KV_VERSION = 1;
constexpr size_t KV_HEADER_SIZE = 4;

static void entry_free(kv_entry *entry)
{
    free(entry->key);
    free(entry->value);
    *entry = (kv_entry){};
}

void kv_destroy(kv_message *message)
{
    for (size_t i = 0; i < message->count; i++) {
        entry_free(&message->entries[i]);
    }
    free(message->entries);
    *message = (kv_message){};
}

kv_status kv_parse(const uint8_t *data, size_t len, kv_message *out)
{
    *out = (kv_message){};
    if (len < KV_HEADER_SIZE) {
        return KV_TRUNCATED;
    }
    if (data[0] != 'K' || data[1] != 'V') {
        return KV_BAD_MAGIC;
    }
    if (data[2] != KV_VERSION) {
        return KV_BAD_VERSION;
    }
    size_t declared = data[3];

    kv_message message = {.version = data[2]};
    if (declared > 0) {
        message.entries = calloc(declared, sizeof *message.entries);
        if (message.entries == nullptr) {
            return KV_NO_MEMORY;
        }
    }

    size_t pos = KV_HEADER_SIZE;
    kv_status status = KV_OK;
    for (size_t i = 0; i < declared && status == KV_OK; i++) {
        kv_entry entry = {};
        if (pos >= len) {
            status = KV_TRUNCATED;
            break;
        }
        size_t key_len = data[pos++];
        if (key_len == 0) {
            status = KV_EMPTY_KEY;
            break;
        }
        if (key_len > len - pos || len - pos - key_len < 2) {
            status = KV_TRUNCATED;
            break;
        }
        entry.key = malloc(key_len + 1);
        if (entry.key == nullptr) {
            status = KV_NO_MEMORY;
            break;
        }
        memcpy(entry.key, data + pos, key_len);
        entry.key[key_len] = '\0';
        pos += key_len;

        size_t value_len = ((size_t)data[pos] << 8) | data[pos + 1];
        pos += 2;
        if (value_len > len - pos) {
            status = KV_TRUNCATED;
            entry_free(&entry);
            break;
        }
        entry.value = malloc(value_len > 0 ? value_len : 1);
        if (entry.value == nullptr) {
            status = KV_NO_MEMORY;
            entry_free(&entry);
            break;
        }
        memcpy(entry.value, data + pos, value_len);
        entry.value_len = value_len;
        pos += value_len;

        message.entries[message.count++] = entry;
    }

    if (status == KV_OK && pos != len) {
        status = KV_TRAILING_DATA;
    }
    if (status != KV_OK) {
        kv_destroy(&message);
        return status;
    }
    *out = message;
    return KV_OK;
}

const kv_entry *kv_find(const kv_message *message, const char *key)
{
    for (size_t i = 0; i < message->count; i++) {
        if (strcmp(message->entries[i].key, key) == 0) {
            return &message->entries[i];
        }
    }
    return nullptr;
}

const char *kv_status_text(kv_status status)
{
    switch (status) {
    case KV_OK:            return "ok";
    case KV_TRUNCATED:     return "truncated message";
    case KV_BAD_MAGIC:     return "bad magic";
    case KV_BAD_VERSION:   return "unsupported version";
    case KV_EMPTY_KEY:     return "empty key";
    case KV_TRAILING_DATA: return "trailing data";
    case KV_NO_MEMORY:     return "out of memory";
    }
    unreachable();
}
