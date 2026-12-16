#include "hexdump.h"

#include <ctype.h>
#include <errno.h>
#include <stdlib.h>

size_t hexdump_format_line(char *buf, size_t size, unsigned long offset,
                           const unsigned char *bytes, size_t count)
{
    char line[96];
    size_t pos = (size_t)snprintf(line, sizeof line, "%08lx  ", offset);

    for (size_t i = 0; i < BYTES_PER_LINE; i++) {
        if (i < count) {
            pos += (size_t)snprintf(line + pos, sizeof line - pos, "%02x ", bytes[i]);
        } else {
            pos += (size_t)snprintf(line + pos, sizeof line - pos, "   ");
        }
        if (i == 7) {
            line[pos++] = ' ';
        }
    }

    line[pos++] = ' ';
    line[pos++] = '|';
    for (size_t i = 0; i < BYTES_PER_LINE; i++) {
        line[pos++] = i < count && isprint(bytes[i]) ? (char)bytes[i] : (i < count ? '.' : ' ');
    }
    line[pos++] = '|';
    line[pos] = '\0';

    int written = snprintf(buf, size, "%s", line);
    return written < 0 ? 0 : (size_t)written;
}

int hexdump_stream(FILE *in, FILE *out)
{
    unsigned char bytes[BYTES_PER_LINE];
    unsigned long offset = 0;
    size_t count;

    while ((count = fread(bytes, 1, sizeof bytes, in)) > 0) {
        char line[96];
        (void)hexdump_format_line(line, sizeof line, offset, bytes, count);
        if (fprintf(out, "%s\n", line) < 0) {
            return -1;
        }
        offset += count;
    }
    return ferror(in) ? -1 : 0;
}

int hexdump_file(const char *path, FILE *out)
{
    FILE *in = fopen(path, "rb");
    if (in == nullptr) {
        return -1;
    }
    int result = hexdump_stream(in, out);
    int saved = errno;
    if (fclose(in) != 0 && result == 0) {
        return -1;
    }
    errno = saved;
    return result;
}

unsigned char *file_read_all(const char *path, size_t *length)
{
    FILE *in = fopen(path, "rb");
    if (in == nullptr) {
        return nullptr;
    }
    unsigned char *data = nullptr;
    if (fseek(in, 0, SEEK_END) != 0) {
        goto fail;
    }
    long end = ftell(in);
    if (end < 0 || fseek(in, 0, SEEK_SET) != 0) {
        goto fail;
    }
    size_t size = (size_t)end;
    data = malloc(size + 1);
    if (data == nullptr) {
        goto fail;
    }
    if (fread(data, 1, size, in) != size) {
        goto fail;
    }
    data[size] = '\0';
    fclose(in);
    *length = size;
    return data;

fail:
    free(data);
    int saved = errno;
    fclose(in);
    errno = saved;
    return nullptr;
}

bool file_write_all(const char *path, const void *data, size_t length)
{
    FILE *out = fopen(path, "wb");
    if (out == nullptr) {
        return false;
    }
    bool ok = fwrite(data, 1, length, out) == length;
    if (fclose(out) != 0) {
        ok = false;
    }
    return ok;
}
