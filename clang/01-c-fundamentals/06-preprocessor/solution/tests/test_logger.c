#include "../logger.h"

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

static FILE *capture;

static void begin(void)
{
    capture = tmpfile();
    log_set_stream(capture);
}

static void finish(char *buf, size_t size)
{
    fflush(capture);
    rewind(capture);
    size_t n = fread(buf, 1, size - 1, capture);
    buf[n] = '\0';
    log_set_stream(nullptr);
    fclose(capture);
}

static void test_zero_extra_arguments(void)
{
    char out[512];
    begin();
    LOG_ERROR("plain message");
    finish(out, sizeof out);
    CHECK(strncmp(out, "[ERROR] ", 8) == 0);
    CHECK(strstr(out, "test_logger.c:") != nullptr);
    CHECK(strstr(out, "(test_zero_extra_arguments): plain message\n") != nullptr);
}

static void test_format_arguments(void)
{
    char out[512];
    begin();
    LOG_WARN("x=%d y=%s 100%%", 5, "z");
    finish(out, sizeof out);
    CHECK(strncmp(out, "[WARN] ", 7) == 0);
    CHECK(strstr(out, ": x=5 y=z 100%\n") != nullptr);
}

static void test_line_number(void)
{
    char out[512];
    char expected[32];
    begin();
    int line = __LINE__ + 1;
    LOG_ERROR("where");
    finish(out, sizeof out);
    snprintf(expected, sizeof expected, ":%d (", line);
    CHECK(strstr(out, expected) != nullptr);
}

static void test_levels(void)
{
    char out[1024];
    begin();
    LOG_ERROR("e");
    LOG_WARN("w");
    LOG_INFO("i");
    LOG_DEBUG("d");
    finish(out, sizeof out);
    CHECK(strstr(out, "[ERROR]") != nullptr);
    CHECK(strstr(out, "[WARN]") != nullptr);
#if LOG_LEVEL >= LOG_LEVEL_INFO
    CHECK(strstr(out, "[INFO]") != nullptr);
#else
    CHECK(strstr(out, "[INFO]") == nullptr);
#endif
#if LOG_LEVEL >= LOG_LEVEL_DEBUG
    CHECK(strstr(out, "[DEBUG]") != nullptr);
#else
    CHECK(strstr(out, "[DEBUG]") == nullptr);
#endif
}

static void test_disabled_level_skips_arguments(void)
{
    char out[256];
    int calls = 0;
    begin();
    LOG_DEBUG("%d", ++calls);
    finish(out, sizeof out);
#if LOG_LEVEL >= LOG_LEVEL_DEBUG
    CHECK(calls == 1);
#else
    CHECK(calls == 0);
    CHECK(out[0] == '\0');
#endif
}

static void test_statement_shape(void)
{
    char out[512];
    bool flag = false;
    begin();
    if (flag)
        LOG_ERROR("yes");
    else
        LOG_ERROR("no");
    finish(out, sizeof out);
    CHECK(strstr(out, ": no\n") != nullptr);
    CHECK(strstr(out, ": yes\n") == nullptr);
}

int main(void)
{
    test_zero_extra_arguments();
    test_format_arguments();
    test_line_number();
    test_levels();
    test_disabled_level_skips_arguments();
    test_statement_shape();
    printf("%d passed, %d failed (LOG_LEVEL=%d)\n", passed, failed, LOG_LEVEL);
    return failed == 0 ? 0 : 1;
}
