#include "greet.h"

#include <ctype.h>
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

constexpr int MAX_REPEAT = 100;

/* TODO(1): Fill *out with the defaults: name nullptr, shout false, help false, repeat 1.
 * Then read argv[1..argc-1]:
 *   -h or --help  sets help
 *   -s            sets shout
 *   -n COUNT      sets repeat; COUNT is a whole number from 1 to MAX_REPEAT
 *   other text that starts with '-' is an unknown option
 *   any other text is the name (the last one wins)
 * Return ARGS_MISSING_VALUE, ARGS_BAD_NUMBER or ARGS_UNKNOWN_OPTION for errors. */
args_status parse_args(int argc, char *argv[], options *out)
{
    (void)argc;
    (void)argv;
    (void)out;
    return ARGS_UNKNOWN_OPTION;
}

/* TODO(2): Write "Hello, <name>!" into buf with snprintf. Use "world" when name is nullptr.
 * If opt->shout is set, change the written text to upper case.
 * Return the length snprintf reports, as snprintf does. */
size_t format_greeting(char *buf, size_t size, const options *opt)
{
    (void)buf;
    (void)size;
    (void)opt;
    return 0;
}

const char *args_status_text(args_status status)
{
    switch (status) {
    case ARGS_OK:             return "ok";
    case ARGS_UNKNOWN_OPTION: return "unknown option";
    case ARGS_BAD_NUMBER:     return "count must be a number from 1 to 100";
    case ARGS_MISSING_VALUE:  return "option -n needs a value";
    }
    unreachable();
}
