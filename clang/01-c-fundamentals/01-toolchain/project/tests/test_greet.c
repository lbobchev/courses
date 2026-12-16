#include "../greet.h"

#include <stdio.h>
#include <string.h>

static int passed;
static int failed;

#define CHECK(cond)                                                      \
    do {                                                                 \
        if (cond) {                                                      \
            passed++;                                                    \
        } else {                                                         \
            failed++;                                                    \
            fprintf(stderr, "FAIL %s:%d: %s\n", __FILE__, __LINE__, #cond); \
        }                                                                \
    } while (0)

static args_status parse(options *opt, int argc, char *argv[])
{
    return parse_args(argc, argv, opt);
}

static void test_defaults(void)
{
    char *argv[] = {"hello"};
    options opt;
    CHECK(parse(&opt, 1, argv) == ARGS_OK);
    CHECK(opt.name == nullptr);
    CHECK(!opt.shout);
    CHECK(!opt.help);
    CHECK(opt.repeat == 1);
}

static void test_flags(void)
{
    char *argv[] = {"hello", "-s", "-n", "3", "Ada"};
    options opt;
    CHECK(parse(&opt, 5, argv) == ARGS_OK);
    CHECK(opt.shout);
    CHECK(opt.repeat == 3);
    CHECK(opt.name != nullptr && strcmp(opt.name, "Ada") == 0);

    char *help[] = {"hello", "--help"};
    CHECK(parse(&opt, 2, help) == ARGS_OK);
    CHECK(opt.help);
}

static void test_errors(void)
{
    options opt;
    char *unknown[] = {"hello", "-x"};
    CHECK(parse(&opt, 2, unknown) == ARGS_UNKNOWN_OPTION);

    char *missing[] = {"hello", "-n"};
    CHECK(parse(&opt, 2, missing) == ARGS_MISSING_VALUE);

    char *text[] = {"hello", "-n", "abc"};
    CHECK(parse(&opt, 3, text) == ARGS_BAD_NUMBER);

    char *zero[] = {"hello", "-n", "0"};
    CHECK(parse(&opt, 3, zero) == ARGS_BAD_NUMBER);

    char *big[] = {"hello", "-n", "101"};
    CHECK(parse(&opt, 3, big) == ARGS_BAD_NUMBER);

    char *trail[] = {"hello", "-n", "5x"};
    CHECK(parse(&opt, 3, trail) == ARGS_BAD_NUMBER);
}

static void test_format(void)
{
    char buf[64];
    options opt = {.name = nullptr, .shout = false, .help = false, .repeat = 1};
    size_t len = format_greeting(buf, sizeof buf, &opt);
    CHECK(strcmp(buf, "Hello, world!") == 0);
    CHECK(len == 13);

    opt.name = "Ada";
    len = format_greeting(buf, sizeof buf, &opt);
    CHECK(strcmp(buf, "Hello, Ada!") == 0);
    CHECK(len == 11);

    opt.shout = true;
    len = format_greeting(buf, sizeof buf, &opt);
    CHECK(strcmp(buf, "HELLO, ADA!") == 0);
    CHECK(len == 11);
}

static void test_truncation(void)
{
    char buf[8];
    options opt = {.name = "Alexander", .shout = false, .help = false, .repeat = 1};
    size_t len = format_greeting(buf, sizeof buf, &opt);
    CHECK(len == 17);
    CHECK(strlen(buf) == 7);
}

int main(void)
{
    test_defaults();
    test_flags();
    test_errors();
    test_format();
    test_truncation();
    printf("%d passed, %d failed\n", passed, failed);
    return failed == 0 ? 0 : 1;
}
