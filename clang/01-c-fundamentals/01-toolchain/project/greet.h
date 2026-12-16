#ifndef GREET_H
#define GREET_H

#include <stdbool.h>
#include <stddef.h>

typedef struct {
    const char *name;
    bool shout;
    bool help;
    int repeat;
} options;

typedef enum {
    ARGS_OK,
    ARGS_UNKNOWN_OPTION,
    ARGS_BAD_NUMBER,
    ARGS_MISSING_VALUE,
} args_status;

[[nodiscard]] args_status parse_args(int argc, char *argv[], options *out);
[[nodiscard]] size_t format_greeting(char *buf, size_t size, const options *opt);
const char *args_status_text(args_status status);

#endif
