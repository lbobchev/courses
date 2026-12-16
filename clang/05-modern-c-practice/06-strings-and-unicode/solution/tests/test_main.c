#include "check.h"
#include "sv.h"
#include "utf8.h"

#include <stdlib.h>
#include <string.h>

static sv lit(const char *s)
{
    return sv_from_cstr(s);
}

static void test_basics(void)
{
    sv a = lit("hello world");
    CHECK(a.len == 11);
    CHECK(sv_eq(a, lit("hello world")));
    CHECK(!sv_eq(a, lit("hello")));
    CHECK(sv_eq(sv_make("abc", 0), lit("")));
    CHECK(sv_starts_with(a, lit("hello")));
    CHECK(!sv_starts_with(a, lit("world")));
    CHECK(sv_starts_with(a, lit("")));
    CHECK(!sv_starts_with(lit("he"), lit("hello")));
    CHECK(sv_eq(sv_substr(a, 6, 5), lit("world")));
    CHECK(sv_eq(sv_substr(a, 6, 100), lit("world")));
    CHECK(sv_eq(sv_substr(a, 50, 3), lit("")));
    CHECK(sv_from_cstr(nullptr).len == 0);
    sv u = sv_from_u8(u8"café");
    CHECK(u.len == 5);
}

static void test_trim_find_split(void)
{
    CHECK(sv_eq(sv_trim(lit("  \t hi there \n ")), lit("hi there")));
    CHECK(sv_eq(sv_trim(lit("   ")), lit("")));
    CHECK(sv_eq(sv_trim(lit("")), lit("")));
    CHECK(sv_find(lit("abcabc"), lit("ca")) == 2);
    CHECK(sv_find(lit("abc"), lit("")) == 0);
    CHECK(sv_find(lit("abc"), lit("abcd")) == SV_NPOS);
    CHECK(sv_find(lit("abc"), lit("x")) == SV_NPOS);
    sv rest = lit("a,bb,,ccc");
    sv t1 = sv_split_next(&rest, ',');
    sv t2 = sv_split_next(&rest, ',');
    sv t3 = sv_split_next(&rest, ',');
    sv t4 = sv_split_next(&rest, ',');
    CHECK(sv_eq(t1, lit("a")) && sv_eq(t2, lit("bb")));
    CHECK(sv_eq(t3, lit("")) && sv_eq(t4, lit("ccc")));
    CHECK(rest.data == nullptr);
    CHECK(sv_split_next(&rest, ',').data == nullptr);
}

static void test_copy(void)
{
    char *p = sv_to_cstr(sv_substr(lit("hello world"), 0, 5));
    CHECK(p != nullptr && strcmp(p, "hello") == 0);
    free(p);
    char *e = sv_to_cstr(lit(""));
    CHECK(e != nullptr && e[0] == '\0');
    free(e);
    char buf[8];
    CHECK(copy_until(buf, sizeof buf, "key=value", '=') && strcmp(buf, "key") == 0);
    CHECK(copy_until(buf, sizeof buf, "nostop", '=') && strcmp(buf, "nostop") == 0);
    CHECK(!copy_until(buf, sizeof buf, "toolongkey=x", '='));
    CHECK(buf[sizeof buf - 1] == '\0');
    CHECK(copy_until(buf, sizeof buf, "=x", '=') && buf[0] == '\0');
    CHECK(!copy_until(buf, 0, "a", '='));
}

static void test_decode(void)
{
    sv s = sv_from_u8(u8"aé€\U0001F600");
    size_t pos = 0;
    char32_t cp = 0;
    CHECK(utf8_decode(s, &pos, &cp) == UTF8_OK && cp == U'a' && pos == 1);
    CHECK(utf8_decode(s, &pos, &cp) == UTF8_OK && cp == 0xE9 && pos == 3);
    CHECK(utf8_decode(s, &pos, &cp) == UTF8_OK && cp == 0x20AC && pos == 6);
    CHECK(utf8_decode(s, &pos, &cp) == UTF8_OK && cp == 0x1F600 && pos == 10);
    CHECK(utf8_decode(s, &pos, &cp) == UTF8_END && pos == 10);

    static const char *const bad[] = {
        "\x80", "\xC0\xAF", "\xC1\xBF", "\xE0\x80\xAF", "\xED\xA0\x80", "\xF4\x90\x80\x80",
        "\xF8\x88\x80\x80\x80", "\xE2\x82", "\xF0\x9F\x98", "\xC3", "\xC3(", "\xFF",
    };
    for (size_t i = 0; i < sizeof bad / sizeof bad[0]; i++) {
        size_t p = 0;
        CHECK(utf8_decode(sv_from_cstr(bad[i]), &p, &cp) == UTF8_INVALID);
        CHECK(p == 1);
    }
}

static void test_valid_count(void)
{
    CHECK(utf8_valid(lit("")));
    CHECK(utf8_valid(lit("plain ascii")));
    CHECK(utf8_valid(sv_from_u8(u8"é€\U0001F600 \U0010FFFF")));
    CHECK(!utf8_valid(lit("ab\xC0\xAF")));
    CHECK(!utf8_valid(lit("\xED\xA0\x80")));
    CHECK(!utf8_valid(lit("ok\xE2\x82")));
    CHECK(utf8_count(lit("")) == 0);
    CHECK(utf8_count(lit("abc")) == 3);
    CHECK(utf8_count(sv_from_u8(u8"aé€\U0001F600")) == 4);
    CHECK(utf8_count(lit("a\x80")) == SIZE_MAX);
}

static void test_encode(void)
{
    char out[4];
    CHECK(utf8_encode(U'A', out) == 1 && out[0] == 'A');
    CHECK(utf8_encode(0xE9, out) == 2 && memcmp(out, "\xC3\xA9", 2) == 0);
    CHECK(utf8_encode(0x20AC, out) == 3 && memcmp(out, "\xE2\x82\xAC", 3) == 0);
    CHECK(utf8_encode(0x1F600, out) == 4 && memcmp(out, "\xF0\x9F\x98\x80", 4) == 0);
    CHECK(utf8_encode(0x10FFFF, out) == 4);
    CHECK(utf8_encode(0x110000, out) == 0);
    CHECK(utf8_encode(0xD800, out) == 0);
    CHECK(utf8_encode(0xDFFF, out) == 0);
    CHECK(utf8_encode(0, out) == 1 && out[0] == '\0');
    for (char32_t c = 0; c <= 0x10FFFF; c += 0x111) {
        if (c >= 0xD800 && c <= 0xDFFF) {
            continue;
        }
        size_t n = utf8_encode(c, out);
        size_t pos = 0;
        char32_t back = 0;
        CHECK(n > 0);
        CHECK(utf8_decode(sv_make(out, n), &pos, &back) == UTF8_OK && back == c && pos == n);
    }
}

static void test_utf16(void)
{
    char16_t out[8];
    CHECK(utf8_to_utf16(lit("ab"), out, 8) == 2 && out[0] == u'a' && out[1] == u'b');
    CHECK(utf8_to_utf16(sv_from_u8(u8"€"), out, 8) == 1 && out[0] == 0x20AC);
    CHECK(utf8_to_utf16(sv_from_u8(u8"\U0001F600"), out, 8) == 2);
    CHECK(out[0] == 0xD83D && out[1] == 0xDE00);
    CHECK(utf8_to_utf16(sv_from_u8(u8"x\U0001F600"), out, 3) == 3);
    CHECK(utf8_to_utf16(sv_from_u8(u8"x\U0001F600"), out, 2) == SIZE_MAX);
    CHECK(utf8_to_utf16(lit("a\xFF"), out, 8) == SIZE_MAX);
    CHECK(utf8_to_utf16(lit(""), out, 8) == 0);
}

static void test_truncate(void)
{
    sv s = sv_from_u8(u8"aé€\U0001F600");
    CHECK(utf8_truncate(s, 100).len == 10);
    CHECK(utf8_truncate(s, 10).len == 10);
    CHECK(utf8_truncate(s, 9).len == 6);
    CHECK(utf8_truncate(s, 7).len == 6);
    CHECK(utf8_truncate(s, 5).len == 3);
    CHECK(utf8_truncate(s, 2).len == 1);
    CHECK(utf8_truncate(s, 0).len == 0);
    CHECK(utf8_truncate(lit("abc"), 2).len == 2);
}

int main(void)
{
    RUN(test_basics);
    RUN(test_trim_find_split);
    RUN(test_copy);
    RUN(test_decode);
    RUN(test_valid_count);
    RUN(test_encode);
    RUN(test_utf16);
    RUN(test_truncate);
    return check_summary();
}
