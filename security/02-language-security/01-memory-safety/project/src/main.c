#include "safelib.h"

#include <stdio.h>
#include <string.h>

int main(int argc, char **argv)
{
    if (argc != 3) {
        fputs("usage: memtool name|log|label TEXT\n", stderr);
        return 2;
    }
    char line[32];
    snprintf(line, sizeof line, "%s", argv[2]);

    char out[64];
    int rc;
    if (strcmp(argv[1], "name") == 0) {
        rc = copy_name(out, sizeof out, line);
    } else if (strcmp(argv[1], "log") == 0) {
        rc = log_format(out, sizeof out, line);
    } else if (strcmp(argv[1], "label") == 0) {
        rc = read_label(out, sizeof out, (const unsigned char *)line, strlen(line));
        rc = rc < 0 ? -1 : 0;
    } else {
        fputs("unknown command\n", stderr);
        return 2;
    }
    if (rc != 0) {
        fputs("rejected\n", stderr);
        return 1;
    }
    puts(out);
    return 0;
}
