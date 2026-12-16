#include "strutil.h"

#include <stdio.h>

int main(int argc, char *argv[])
{
    if (argc < 2) {
        fprintf(stderr, "Usage: %s <message>\n", argv[0]);
        return 1;
    }
    char line[256];
    int n = log_format(line, sizeof line, "INFO", argv[1]);
    if (n < 0 || (size_t)n >= sizeof line) {
        fprintf(stderr, "message too long\n");
        return 1;
    }
    puts(line);
    return 0;
}
