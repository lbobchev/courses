#include "greet.h"

#include <ctype.h>
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

constexpr int MAX_REPEAT = 100;

args_status parse_args(int argc, char *argv[], options *out)
{
    *out = (options){.name = nullptr, .shout = false, .help = false, .repeat = 1};

    for (int i = 1; i < argc; i++) {
        const char *arg = argv[i];
        if (strcmp(arg, "-h") == 0 || strcmp(arg, "--help") == 0) {
            out->help = true;
        } else if (strcmp(arg, "-s") == 0) {
            out->shout = true;
        } else if (strcmp(arg, "-n") == 0) {
            if (i + 1 >= argc) {
                return ARGS_MISSING_VALUE;
            }
            char *end = nullptr;
            errno = 0;
            long value = strtol(argv[++i], &end, 10);
            if (errno != 0 || *end != '\0' || end == argv[i] || value < 1 || value > MAX_REPEAT) {
                return ARGS_BAD_NUMBER;
            }
            out->repeat = (int)value;
        } else if (arg[0] == '-') {
            return ARGS_UNKNOWN_OPTION;
        } else {
            out->name = arg;
        }
    }
    return ARGS_OK;
}

size_t format_greeting(char *buf, size_t size, const options *opt)
{
    const char *name = opt->name != nullptr ? opt->name : "world";
    int written = snprintf(buf, size, "Hello, %s!", name);
    if (written < 0) {
        return 0;
    }
    if (opt->shout) {
        for (size_t i = 0; i < size && buf[i] != '\0'; i++) {
            buf[i] = (char)toupper((unsigned char)buf[i]);
        }
    }
    return (size_t)written;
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
