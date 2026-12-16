#include "counter.h"
#include "report.h"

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

static counts count_text(const char *text)
{
    counts c;
    counts_init(&c);
    counts_add(&c, text, strlen(text));
    return c;
}

static void test_empty(void)
{
    counts c = count_text("");
    CHECK(c.lines == 0 && c.words == 0 && c.bytes == 0);
    CHECK(!c.in_word);
}

static void test_simple(void)
{
    counts c = count_text("hello world\n");
    CHECK(c.lines == 1);
    CHECK(c.words == 2);
    CHECK(c.bytes == 12);
}

static void test_no_trailing_newline(void)
{
    counts c = count_text("one two three");
    CHECK(c.lines == 0);
    CHECK(c.words == 3);
    CHECK(c.bytes == 13);
}

static void test_whitespace_kinds(void)
{
    counts c = count_text("  a\tb\r\nc\v\fd  \n\n");
    CHECK(c.words == 4);
    CHECK(c.lines == 3);
    counts blank = count_text(" \t\n \n");
    CHECK(blank.words == 0);
    CHECK(blank.lines == 2);
}

static void test_chunk_boundary(void)
{
    counts c;
    counts_init(&c);
    counts_add(&c, "hel", 3);
    counts_add(&c, "lo wor", 6);
    counts_add(&c, "ld\nnext", 7);
    CHECK(c.words == 3);
    CHECK(c.lines == 1);
    CHECK(c.bytes == 16);
    counts_add(&c, "", 0);
    CHECK(c.words == 3);
}

static void test_binary_bytes(void)
{
    const char data[] = {'a', 0, 'b', (char)0xFF, ' ', (char)0xA0, 'c'};
    counts c;
    counts_init(&c);
    counts_add(&c, data, sizeof data);
    CHECK(c.words == 2);
    CHECK(c.bytes == 7);
}

static void test_init(void)
{
    counts c = {.lines = 9, .words = 9, .bytes = 9, .in_word = true};
    counts_init(&c);
    CHECK(c.lines == 0 && c.words == 0 && c.bytes == 0 && !c.in_word);
}

static void test_call_counter(void)
{
    size_t before = counts_calls();
    counts c;
    counts_init(&c);
    counts_add(&c, "a", 1);
    counts_add(&c, "b", 1);
    CHECK(counts_calls() == before + 2);
}

static void test_version(void)
{
    CHECK(strcmp(wc_version, "1.0.0") == 0);
}

static void test_format(void)
{
    counts c = count_text("hello world\n");
    char buf[64] = {};
    size_t n = counts_format(buf, sizeof buf, &c, "file.txt");
    CHECK(strcmp(buf, "      1       2      12 file.txt") == 0);
    CHECK(n == strlen(buf));
    char small[8] = {};
    n = counts_format(small, sizeof small, &c, "file.txt");
    CHECK(n == 32);
    CHECK(strlen(small) == 7);
}

int main(void)
{
    test_empty();
    test_simple();
    test_no_trailing_newline();
    test_whitespace_kinds();
    test_chunk_boundary();
    test_binary_bytes();
    test_init();
    test_call_counter();
    test_version();
    test_format();
    printf("%d passed, %d failed\n", passed, failed);
    return failed == 0 ? 0 : 1;
}
