#include "../strutil.h"

#include <stdio.h>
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

constexpr unsigned char GUARD = 0xAA;
constexpr size_t GUARD_SIZE = 8;

struct guarded {
    char buf[16];
    unsigned char guard[GUARD_SIZE];
};

static void guard_init(struct guarded *g)
{
    memset(g->buf, 'x', sizeof g->buf);
    memset(g->guard, GUARD, GUARD_SIZE);
}

static bool guard_ok(const struct guarded *g)
{
    for (size_t i = 0; i < GUARD_SIZE; i++) {
        if (g->guard[i] != GUARD) {
            return false;
        }
    }
    return true;
}

static void test_copy(void)
{
    struct guarded g;
    guard_init(&g);
    size_t r = sstr_copy(g.buf, 16, "hello");
    CHECK(r == 5);
    CHECK(strcmp(g.buf, "hello") == 0);

    guard_init(&g);
    r = sstr_copy(g.buf, 5, "hello world");
    CHECK(r == 11);
    CHECK(strcmp(g.buf, "hell") == 0);
    CHECK(g.buf[5] == 'x');
    CHECK(guard_ok(&g));

    guard_init(&g);
    r = sstr_copy(g.buf, 0, "abc");
    CHECK(r == 3);
    CHECK(g.buf[0] == 'x');

    guard_init(&g);
    r = sstr_copy(g.buf, 1, "abc");
    CHECK(r == 3);
    CHECK(g.buf[0] == '\0');
    CHECK(guard_ok(&g));

    guard_init(&g);
    r = sstr_copy(g.buf, 16, "");
    CHECK(r == 0);
    CHECK(g.buf[0] == '\0');
}

static void test_cat(void)
{
    struct guarded g;
    guard_init(&g);
    sstr_copy(g.buf, 16, "abc");
    size_t r = sstr_cat(g.buf, 16, "def");
    CHECK(r == 6);
    CHECK(strcmp(g.buf, "abcdef") == 0);

    guard_init(&g);
    sstr_copy(g.buf, 16, "0123456789");
    r = sstr_cat(g.buf, 16, "abcdefghij");
    CHECK(r == 20);
    CHECK(strlen(g.buf) == 15);
    CHECK(strcmp(g.buf, "0123456789abcde") == 0);
    CHECK(guard_ok(&g));

    guard_init(&g);
    sstr_copy(g.buf, 16, "abc");
    r = sstr_cat(g.buf, 4, "def");
    CHECK(r == 6);
    CHECK(strcmp(g.buf, "abc") == 0);
    CHECK(g.buf[4] == 'x');

    guard_init(&g);
    r = sstr_cat(g.buf, 0, "def");
    CHECK(r == 3);
    CHECK(g.buf[0] == 'x');

    char unterminated[4] = {'a', 'b', 'c', 'd'};
    r = sstr_cat(unterminated, sizeof unterminated, "zz");
    CHECK(r == 6);
    CHECK(unterminated[3] == 'd');
}

static void test_parse_int(void)
{
    int v = -1;
    CHECK(parse_int("42", &v) && v == 42);
    CHECK(parse_int("-17", &v) && v == -17);
    CHECK(parse_int("2147483647", &v) && v == 2147483647);
    v = 5;
    CHECK(!parse_int("2147483648", &v));
    CHECK(!parse_int("99999999999999999999", &v));
    CHECK(!parse_int("", &v));
    CHECK(!parse_int(" 7", &v));
    CHECK(!parse_int("7 ", &v));
    CHECK(!parse_int("12abc", &v));
    CHECK(!parse_int("abc", &v));
    CHECK(!parse_int(nullptr, &v));
    CHECK(v == 5);
}

static void test_trim(void)
{
    char a[] = "  hello \t\n";
    CHECK(str_trim(a) == 5);
    CHECK(strcmp(a, "hello") == 0);

    char b[] = "no-space";
    CHECK(str_trim(b) == 8);
    CHECK(strcmp(b, "no-space") == 0);

    char c[] = " \t ";
    CHECK(str_trim(c) == 0);
    CHECK(c[0] == '\0');

    char d[] = "";
    CHECK(str_trim(d) == 0);

    char e[] = "a b";
    CHECK(str_trim(e) == 3);
    CHECK(strcmp(e, "a b") == 0);

    char f[] = "\xE9 x ";
    CHECK(str_trim(f) == 3);
}

static void test_log_format(void)
{
    char out[64];
    int n = log_format(out, sizeof out, "INFO", "started");
    CHECK(n == 14);
    CHECK(strcmp(out, "[INFO] started") == 0);

    n = log_format(out, sizeof out, "WARN", "100%d %x");
    CHECK(strcmp(out, "[WARN] 100%d %x") == 0);
    CHECK(n == (int)strlen("[WARN] 100%d %x"));

    char small[8];
    n = log_format(small, sizeof small, "ERROR", "disk full");
    CHECK(n == 17);
    CHECK(strlen(small) == 7);
    CHECK(strcmp(small, "[ERROR]") == 0);
}

int main(void)
{
    test_copy();
    test_cat();
    test_parse_int();
    test_trim();
    test_log_format();
    printf("%d passed, %d failed\n", passed, failed);
    return failed == 0 ? 0 : 1;
}
