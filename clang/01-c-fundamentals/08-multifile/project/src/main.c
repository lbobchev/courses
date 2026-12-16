#include "counter.h"
#include "report.h"

#include <errno.h>
#include <stdio.h>
#include <string.h>

static int count_file(const char *path, counts *total)
{
    FILE *in = strcmp(path, "-") == 0 ? stdin : fopen(path, "rb");
    if (in == nullptr) {
        fprintf(stderr, "wc_tool: %s: %s\n", path, strerror(errno));
        return -1;
    }
    counts c;
    counts_init(&c);
    char chunk[4096];
    size_t n;
    while ((n = fread(chunk, 1, sizeof chunk, in)) > 0) {
        counts_add(&c, chunk, n);
    }
    int status = ferror(in) ? -1 : 0;
    if (in != stdin) {
        fclose(in);
    }
    char line[128];
    (void)counts_format(line, sizeof line, &c, path);
    puts(line);
    total->lines += c.lines;
    total->words += c.words;
    total->bytes += c.bytes;
    return status;
}

int main(int argc, char *argv[])
{
    if (argc == 2 && strcmp(argv[1], "--version") == 0) {
        printf("wc_tool %s\n", wc_version);
        return 0;
    }
    counts total;
    counts_init(&total);
    int status = 0;
    if (argc < 2) {
        status = count_file("-", &total) == 0 ? 0 : 1;
    }
    for (int i = 1; i < argc; i++) {
        if (count_file(argv[i], &total) != 0) {
            status = 1;
        }
    }
    if (argc > 2) {
        char line[128];
        (void)counts_format(line, sizeof line, &total, "total");
        puts(line);
    }
    return status;
}
