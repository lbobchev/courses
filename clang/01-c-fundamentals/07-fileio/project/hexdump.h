#ifndef HEXDUMP_H
#define HEXDUMP_H

#include <stdbool.h>
#include <stddef.h>
#include <stdio.h>

constexpr size_t BYTES_PER_LINE = 16;

size_t hexdump_format_line(char *buf, size_t size, unsigned long offset,
                           const unsigned char *bytes, size_t count);
[[nodiscard]] int hexdump_stream(FILE *in, FILE *out);
[[nodiscard]] int hexdump_file(const char *path, FILE *out);
[[nodiscard]] unsigned char *file_read_all(const char *path, size_t *length);
[[nodiscard]] bool file_write_all(const char *path, const void *data, size_t length);

#endif
