#include "../parser.h"

#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static int passed;
static int failed;

#define CHECK(cond)                                                         \
    do {                                                                    \
        if (cond) {                                                         \
            passed++;                                                       \
        } else {                                                            \
            failed++;                                                       \
            fprintf(stderr, "FAIL %s:%d: %s\n", __FILE__, __LINE__, #cond); \
        }                                                                   \
    } while (0)

static const uint8_t SAMPLE[] = {
    'K', 'V', 1, 2,
    3, 'a', 'g', 'e', 0, 2, '4', '2',
    4, 'n', 'a', 'm', 'e', 0, 3, 'B', 'o', 'b',
};

static uint8_t *exact_copy(const uint8_t *data, size_t len)
{
    uint8_t *copy = malloc(len > 0 ? len : 1);
    if (copy != nullptr && len > 0) {
        memcpy(copy, data, len);
    }
    return copy;
}

static kv_status parse_copy(const uint8_t *data, size_t len, kv_message *out)
{
    uint8_t *copy = exact_copy(data, len);
    kv_status status = kv_parse(copy, len, out);
    free(copy);
    return status;
}

static void test_valid_message(void)
{
    kv_message m;
    CHECK(parse_copy(SAMPLE, sizeof SAMPLE, &m) == KV_OK);
    CHECK(m.version == 1);
    CHECK(m.count == 2);
    if (m.count == 2) {
        CHECK(strcmp(m.entries[0].key, "age") == 0);
        CHECK(m.entries[0].value_len == 2);
        CHECK(memcmp(m.entries[0].value, "42", 2) == 0);
        CHECK(strcmp(m.entries[1].key, "name") == 0);
        CHECK(m.entries[1].value_len == 3);
    }
    kv_destroy(&m);
    CHECK(m.count == 0 && m.entries == nullptr);
    kv_destroy(&m);
}

static void test_empty_and_zero_length_value(void)
{
    const uint8_t empty[] = {'K', 'V', 1, 0};
    kv_message m;
    CHECK(parse_copy(empty, sizeof empty, &m) == KV_OK);
    CHECK(m.count == 0);
    kv_destroy(&m);

    const uint8_t zero_value[] = {'K', 'V', 1, 1, 1, 'x', 0, 0};
    CHECK(parse_copy(zero_value, sizeof zero_value, &m) == KV_OK);
    CHECK(m.count == 1 && m.entries[0].value_len == 0);
    kv_destroy(&m);
}

static void test_header_errors(void)
{
    kv_message m;
    const uint8_t magic[] = {'K', 'X', 1, 0};
    CHECK(parse_copy(magic, sizeof magic, &m) == KV_BAD_MAGIC);
    const uint8_t version[] = {'K', 'V', 2, 0};
    CHECK(parse_copy(version, sizeof version, &m) == KV_BAD_VERSION);
    CHECK(parse_copy(SAMPLE, 3, &m) == KV_TRUNCATED);
    CHECK(parse_copy(SAMPLE, 0, &m) == KV_TRUNCATED);
    const uint8_t empty_key[] = {'K', 'V', 1, 1, 0, 0, 0};
    CHECK(parse_copy(empty_key, sizeof empty_key, &m) == KV_EMPTY_KEY);
}

static void test_every_truncation(void)
{
    bool all_truncated = true;
    for (size_t len = 0; len < sizeof SAMPLE; len++) {
        kv_message m;
        if (parse_copy(SAMPLE, len, &m) != KV_TRUNCATED) {
            all_truncated = false;
            fprintf(stderr, "prefix length %zu was not reported as truncated\n", len);
        }
    }
    CHECK(all_truncated);
}

static void test_value_longer_than_data(void)
{
    const uint8_t one_too_long[] = {'K', 'V', 1, 1, 1, 'k', 0, 1};
    kv_message m;
    CHECK(parse_copy(one_too_long, sizeof one_too_long, &m) == KV_TRUNCATED);
    const uint8_t huge[] = {'K', 'V', 1, 1, 1, 'k', 0xFF, 0xFF, 'x'};
    CHECK(parse_copy(huge, sizeof huge, &m) == KV_TRUNCATED);
    const uint8_t short_key[] = {'K', 'V', 1, 1, 200, 'k'};
    CHECK(parse_copy(short_key, sizeof short_key, &m) == KV_TRUNCATED);
    const uint8_t no_length[] = {'K', 'V', 1, 1, 1, 'k', 0};
    CHECK(parse_copy(no_length, sizeof no_length, &m) == KV_TRUNCATED);
}

static void test_trailing_data(void)
{
    uint8_t extended[sizeof SAMPLE + 1];
    memcpy(extended, SAMPLE, sizeof SAMPLE);
    extended[sizeof SAMPLE] = 0xFF;
    kv_message m;
    CHECK(parse_copy(extended, sizeof extended, &m) == KV_TRAILING_DATA);
}

static void test_many_entries_and_long_key(void)
{
    uint8_t message[4 + 255 * 6] = {'K', 'V', 1, 255};
    size_t pos = 4;
    for (int i = 0; i < 255; i++) {
        message[pos++] = 3;
        message[pos++] = 'k';
        message[pos++] = (uint8_t)('a' + i % 26);
        message[pos++] = (uint8_t)('a' + i / 26);
        message[pos++] = 0;
        message[pos++] = 0;
    }
    kv_message m;
    CHECK(parse_copy(message, pos, &m) == KV_OK);
    CHECK(m.count == 255);
    kv_destroy(&m);

    uint8_t long_key[4 + 1 + 255 + 2] = {'K', 'V', 1, 1, 255};
    memset(long_key + 5, 'z', 255);
    CHECK(parse_copy(long_key, sizeof long_key, &m) == KV_OK);
    CHECK(m.count == 1 && strlen(m.entries[0].key) == 255);
    kv_destroy(&m);
}

static void test_find(void)
{
    kv_message m;
    CHECK(parse_copy(SAMPLE, sizeof SAMPLE, &m) == KV_OK);
    const kv_entry *e = kv_find(&m, "name");
    CHECK(e != nullptr && e == &m.entries[1]);
    CHECK(kv_find(&m, "age") == &m.entries[0]);
    CHECK(kv_find(&m, "ag") == nullptr);
    CHECK(kv_find(&m, "agex") == nullptr);
    CHECK(kv_find(&m, "") == nullptr);
    CHECK(kv_find(&m, "missing") == nullptr);
    kv_destroy(&m);

    const uint8_t duplicates[] = {'K', 'V', 1, 2, 1, 'a', 0, 1, '1', 1, 'a', 0, 1, '2'};
    CHECK(parse_copy(duplicates, sizeof duplicates, &m) == KV_OK);
    const kv_entry *first = kv_find(&m, "a");
    CHECK(first != nullptr && first->value[0] == '1');
    kv_destroy(&m);
}

static void test_status_text(void)
{
    CHECK(strcmp(kv_status_text(KV_OK), "ok") == 0);
    CHECK(strcmp(kv_status_text(KV_TRUNCATED), "truncated message") == 0);
    CHECK(strcmp(kv_status_text(KV_BAD_MAGIC), "bad magic") == 0);
    CHECK(strcmp(kv_status_text(KV_BAD_VERSION), "unsupported version") == 0);
    CHECK(strcmp(kv_status_text(KV_EMPTY_KEY), "empty key") == 0);
    CHECK(strcmp(kv_status_text(KV_TRAILING_DATA), "trailing data") == 0);
    CHECK(strcmp(kv_status_text(KV_NO_MEMORY), "out of memory") == 0);
}

int main(void)
{
    test_valid_message();
    test_empty_and_zero_length_value();
    test_header_errors();
    test_every_truncation();
    test_value_longer_than_data();
    test_trailing_data();
    test_many_entries_and_long_key();
    test_find();
    test_status_text();
    printf("%d passed, %d failed\n", passed, failed);
    return failed == 0 ? 0 : 1;
}
