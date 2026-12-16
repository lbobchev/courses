#include "request.h"
#include "secure.h"

#include <stdio.h>
#include <string.h>

int main(void)
{
    uint8_t buf[64];
    size_t n = fread(buf, 1, sizeof buf, stdin);
    header h;
    if (parse_header(buf, n, &h) != 0) {
        fprintf(stderr, "bad header\n");
        return 1;
    }
    char name[16];
    char line[96];
    if (n > HEADER_SIZE && copy_field(name, sizeof name, buf + HEADER_SIZE, n - HEADER_SIZE) == 0) {
        snprintf(line, sizeof line, "id=%u name=%s", (unsigned)h.request_id, name);
    } else {
        snprintf(line, sizeof line, "id=%u", (unsigned)h.request_id);
    }
    char out[128];
    log_line(out, sizeof out, line);
    puts(out);
    secure_zero(buf, sizeof buf);
    return 0;
}
