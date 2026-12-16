#include "parse.h"

#include <stdint.h>
#include <stdlib.h>
#include <string.h>

int LLVMFuzzerTestOneInput(const uint8_t *data, size_t size)
{
    char *line = malloc(size + 1);
    if (line == nullptr) {
        return 0;
    }
    memcpy(line, data, size);
    line[size] = '\0';
    int channel;
    int value;
    if (parse_sample_line(line, &channel, &value) == 0) {
        char buf[64];
        int n = format_sample_line(buf, sizeof buf, channel, value);
        int ch2;
        int v2;
        if (n < 0 || parse_sample_line(buf, &ch2, &v2) != 0 || ch2 != channel || v2 != value) {
            abort();
        }
    }
    free(line);
    return 0;
}
