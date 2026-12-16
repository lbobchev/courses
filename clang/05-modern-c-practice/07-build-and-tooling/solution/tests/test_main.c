#include "check.h"
#include "textstat/textstat.h"

#include <string.h>

static ts_stats count(const char *s)
{
    return ts_count(s, strlen(s));
}

static void test_empty_and_single(void)
{
    ts_stats e = count("");
    CHECK(e.lines == 0 && e.words == 0 && e.bytes == 0);
    ts_stats a = count("word");
    CHECK(a.lines == 1 && a.words == 1 && a.bytes == 4);
    ts_stats b = count("word\n");
    CHECK(b.lines == 1 && b.words == 1 && b.bytes == 5);
}

static void test_many(void)
{
    ts_stats s = count("hello world\n\n  the   quick\tfox \nlast");
    CHECK(s.lines == 4);
    CHECK(s.words == 6);
    CHECK(s.bytes == strlen("hello world\n\n  the   quick\tfox \nlast"));
    ts_stats w = count("   \n\t\n");
    CHECK(w.lines == 2 && w.words == 0);
}

static void test_embedded_zero(void)
{
    ts_stats z = ts_count("ab\0cd ef", 8);
    CHECK(z.words == 2 && z.bytes == 8 && z.lines == 1);
}

static void test_version(void)
{
    CHECK(strcmp(ts_version(), "1.2.0") == 0);
}

int main(void)
{
    RUN(test_empty_and_single);
    RUN(test_many);
    RUN(test_embedded_zero);
    RUN(test_version);
    return check_summary();
}
