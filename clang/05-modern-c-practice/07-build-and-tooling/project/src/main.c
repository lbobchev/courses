#include "textstat/textstat.h"

#include <stdio.h>
#include <stdlib.h>

int main(int argc, char **argv)
{
    if (argc != 2) {
        fprintf(stderr, "usage: tsstat FILE\n");
        return 2;
    }
    FILE *f = fopen(argv[1], "rb");
    if (f == nullptr) {
        perror(argv[1]);
        return 1;
    }
    size_t cap = 4096;
    size_t len = 0;
    char *buf = malloc(cap);
    int rc = 0;
    while (buf != nullptr) {
        if (len == cap) {
            char *bigger = realloc(buf, cap * 2);
            if (bigger == nullptr) {
                free(buf);
                buf = nullptr;
                break;
            }
            buf = bigger;
            cap *= 2;
        }
        size_t room = cap - len;
        size_t got = fread(buf + len, 1, room, f);
        len += got;
        if (got < room) {
            break;
        }
    }
    if (buf == nullptr || ferror(f)) {
        fprintf(stderr, "tsstat: read error\n");
        rc = 1;
    } else {
        ts_stats st = ts_count(buf, len);
        printf("lines=%zu words=%zu bytes=%zu\n", st.lines, st.words, st.bytes);
    }
    free(buf);
    fclose(f);
    return rc;
}
