#include "parser.h"

#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

int main(int argc, char *argv[])
{
    if (argc != 2) {
        fprintf(stderr, "Usage: %s <file>\n", argv[0]);
        return 2;
    }
    FILE *in = fopen(argv[1], "rb");
    if (in == nullptr) {
        fprintf(stderr, "%s: %s\n", argv[1], strerror(errno));
        return 1;
    }
    uint8_t buffer[65536];
    size_t length = fread(buffer, 1, sizeof buffer, in);
    fclose(in);

    kv_message message;
    kv_status status = kv_parse(buffer, length, &message);
    if (status != KV_OK) {
        fprintf(stderr, "%s: %s\n", argv[1], kv_status_text(status));
        return 1;
    }
    for (size_t i = 0; i < message.count; i++) {
        printf("%s = %zu bytes\n", message.entries[i].key, message.entries[i].value_len);
    }
    kv_destroy(&message);
    return 0;
}
