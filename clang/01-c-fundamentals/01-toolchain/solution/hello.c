#include "greet.h"

#include <stdio.h>

int main(int argc, char *argv[])
{
    options opt;
    args_status status = parse_args(argc, argv, &opt);
    if (status != ARGS_OK) {
        fprintf(stderr, "%s: %s\n", argv[0], args_status_text(status));
        return 2;
    }
    if (opt.help) {
        printf("Usage: %s [-s] [-n COUNT] [NAME]\n", argv[0]);
        return 0;
    }

    char line[128];
    size_t length = format_greeting(line, sizeof line, &opt);
    if (length >= sizeof line) {
        fprintf(stderr, "%s: name is too long\n", argv[0]);
        return 1;
    }
    for (int i = 0; i < opt.repeat; i++) {
        puts(line);
    }
    return 0;
}
