#include "check.h"
#include "request.h"
#include "secure.h"

#include <stdlib.h>
#include <string.h>

static uint8_t *heap_copy(const void *data, size_t n)
{
    uint8_t *p = malloc(n);
    CHECK(p != nullptr);
    memcpy(p, data, n);
    return p;
}

static void test_parse_header(void)
{
    static const uint8_t good[8] = {1, 0x80, 0x01, 0x02, 0xDE, 0xAD, 0xBE, 0xEF};
    uint8_t *buf = heap_copy(good, sizeof good);
    header h = {};
    CHECK(parse_header(buf, 8, &h) == 0);
    CHECK(h.version == 1 && h.flags == 0x80 && h.body_len == 0x0102 && h.request_id == 0xDEADBEEFu);
    free(buf);
    for (size_t len = 1; len < 8; len++) {
        uint8_t *shortbuf = heap_copy(good, len);
        CHECK(parse_header(shortbuf, len, &h) == -1);
        free(shortbuf);
    }
    CHECK(parse_header(nullptr, 8, &h) == -1);
    uint8_t bad_version[8] = {2, 0, 0, 0, 0, 0, 0, 0};
    CHECK(parse_header(bad_version, 8, &h) == -1);
}

static void test_copy_field(void)
{
    char *dst = malloc(8);
    CHECK(dst != nullptr);
    static const uint8_t text[] = "abcdefghijklmnopqrstuvwxyz";
    CHECK(copy_field(dst, 8, text, 7) == 0 && strcmp(dst, "abcdefg") == 0);
    CHECK(copy_field(dst, 8, text, 0) == 0 && dst[0] == '\0');
    CHECK(copy_field(dst, 8, text, 8) == -1);
    CHECK(copy_field(dst, 8, text, 26) == -1);
    CHECK(copy_field(dst, 8, text, SIZE_MAX) == -1);
    CHECK(copy_field(dst, 0, text, 0) == -1);
    CHECK(copy_field(nullptr, 8, text, 1) == -1);
    free(dst);
}

static void test_records_new(void)
{
    uint8_t *r = records_new(10, 24);
    CHECK(r != nullptr);
    for (size_t i = 0; i < 240; i++) {
        CHECK(r[i] == 0);
    }
    free(r);
    CHECK(records_new(65537, 65537) == nullptr);
    CHECK(records_new(0, 24) == nullptr);
    CHECK(records_new(24, 0) == nullptr);
    CHECK(records_new(UINT32_MAX, 2) == nullptr);
    CHECK(records_new(0x10000, 0x10000) == nullptr);
    void *edge = records_new(1u << 20, 16);
    CHECK(edge != nullptr);
    free(edge);
    CHECK(records_new(1u << 20, 17) == nullptr);
}

static void test_read_prefixed(void)
{
    uint8_t out[8];
    size_t n = 99;
    const uint8_t ok[] = {0x00, 0x03, 'a', 'b', 'c', 'x'};
    uint8_t *buf = heap_copy(ok, sizeof ok);
    CHECK(read_prefixed(buf, sizeof ok, out, sizeof out, &n) == 0 && n == 3 && memcmp(out, "abc", 3) == 0);
    free(buf);

    const uint8_t neg[] = {0xFF, 0xFF, 1, 2, 3, 4, 5, 6, 7, 8};
    buf = heap_copy(neg, sizeof neg);
    n = 99;
    CHECK(read_prefixed(buf, sizeof neg, out, sizeof out, &n) == -1);
    free(buf);
    const uint8_t neg2[] = {0x80, 0x00, 1, 2, 3, 4};
    buf = heap_copy(neg2, sizeof neg2);
    CHECK(read_prefixed(buf, sizeof neg2, out, sizeof out, &n) == -1);
    free(buf);

    const uint8_t too_big[] = {0x00, 0x09, 1, 2, 3, 4, 5, 6, 7, 8, 9};
    buf = heap_copy(too_big, sizeof too_big);
    CHECK(read_prefixed(buf, sizeof too_big, out, sizeof out, &n) == -1);
    free(buf);

    const uint8_t cut[] = {0x00, 0x05, 1, 2};
    buf = heap_copy(cut, sizeof cut);
    CHECK(read_prefixed(buf, sizeof cut, out, sizeof out, &n) == -1);
    free(buf);

    const uint8_t one[] = {0x00};
    buf = heap_copy(one, sizeof one);
    CHECK(read_prefixed(buf, sizeof one, out, sizeof out, &n) == -1);
    free(buf);

    const uint8_t exact[] = {0x00, 0x08, 1, 2, 3, 4, 5, 6, 7, 8};
    buf = heap_copy(exact, sizeof exact);
    CHECK(read_prefixed(buf, sizeof exact, out, sizeof out, &n) == 0 && n == 8);
    free(buf);
}

static void test_log_line(void)
{
    char out[64];
    CHECK(log_line(out, sizeof out, "hello") == 0 && strcmp(out, "log: hello") == 0);
    CHECK(log_line(out, sizeof out, "50%d%s%n done") == 0 && strcmp(out, "log: 50%d%s%n done") == 0);
    CHECK(log_line(out, sizeof out, "%x %x %x %x") == 0 && strcmp(out, "log: %x %x %x %x") == 0);
    char *small = malloc(8);
    CHECK(small != nullptr);
    CHECK(log_line(small, 8, "too long for the buffer") == -1);
    CHECK(small[7] == '\0');
    free(small);
    CHECK(log_line(out, sizeof out, nullptr) == -1);
}

static void test_session(void)
{
    session s;
    CHECK(session_open(&s, "abc") == 0 && s.token_len == 3 && strcmp(s.token, "abc") == 0);
    CHECK(session_rotate(&s, 'x') == 0 && s.token_len == 4 && strcmp(s.token, "abcx") == 0);
    CHECK(session_rotate(&s, 'y') == 0 && s.token_len == 5 && strcmp(s.token, "abcxy") == 0);
    session_close(&s);
    CHECK(s.token == nullptr && s.token_len == 0);
    session_close(&s);
    CHECK(session_open(&s, nullptr) == -1);
    session_close(nullptr);
}

static void test_path_is_safe(void)
{
    static const char *const safe[] = {"a/b.txt", "a/./b", "dir/..hidden", "a..b/c", "...", "file", "a/b/c/d.txt"};
    static const char *const unsafe[] = {"../x", "a/../b", "a/..", "..", "/etc/passwd", "", "a\\b", "a/../../x",
                                         "x/./../y", "a\nb", "a//..//b", "./../x"};
    for (size_t i = 0; i < sizeof safe / sizeof safe[0]; i++) {
        CHECK(path_is_safe(safe[i]));
    }
    for (size_t i = 0; i < sizeof unsafe / sizeof unsafe[0]; i++) {
        CHECK(!path_is_safe(unsafe[i]));
    }
    CHECK(!path_is_safe(nullptr));
}

static void test_secure_zero(void)
{
    unsigned char key[64];
    memset(key, 0xAA, sizeof key);
    secure_zero(key, sizeof key);
    for (size_t i = 0; i < sizeof key; i++) {
        CHECK(key[i] == 0);
    }
    memset(key, 0xAA, sizeof key);
    secure_zero(key + 8, 16);
    CHECK(key[7] == 0xAA && key[8] == 0 && key[23] == 0 && key[24] == 0xAA);
    secure_zero(nullptr, 0);
}

int main(void)
{
    RUN(test_parse_header);
    RUN(test_copy_field);
    RUN(test_records_new);
    RUN(test_read_prefixed);
    RUN(test_log_line);
    RUN(test_session);
    RUN(test_path_is_safe);
    RUN(test_secure_zero);
    return check_summary();
}
