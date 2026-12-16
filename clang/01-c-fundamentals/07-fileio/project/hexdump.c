#include "hexdump.h"

#include <ctype.h>
#include <errno.h>
#include <stdlib.h>

/* TODO(1): Write one dump line into buf with this exact layout (no newline):
 *   "%08lx  " for the offset, then 16 byte slots, then " |", the 16 text characters, "|".
 * A byte slot is "%02x " for a real byte and three spaces for a missing byte (i >= count).
 * Add one extra space after slot 7 (the middle gap). The text column shows the character when
 * isprint (cast to unsigned char is already done: bytes are unsigned char), '.' when not printable,
 * and ' ' for a missing byte, so the line always has the same length.
 * Return the length of the line (as snprintf does). Do not write more than size bytes. */
size_t hexdump_format_line(char *buf, size_t size, unsigned long offset,
                           const unsigned char *bytes, size_t count)
{
    (void)buf;
    (void)size;
    (void)offset;
    (void)bytes;
    (void)count;
    return 0;
}

/* TODO(2): Read `in` in blocks of BYTES_PER_LINE with fread. For each block write the line from
 * hexdump_format_line and a newline to `out`; the offset grows by the number of bytes read.
 * Return 0 at the end of the input. Return -1 when reading fails (use ferror) or when writing fails. */
int hexdump_stream(FILE *in, FILE *out)
{
    (void)in;
    (void)out;
    return -1;
}

/* TODO(3): Open path in binary mode ("rb"), call hexdump_stream, close the file.
 * Return 0 on success and -1 on failure. When fopen fails, return -1 and leave errno as fopen set it.
 * Also report a failing fclose. */
int hexdump_file(const char *path, FILE *out)
{
    (void)path;
    (void)out;
    return -1;
}

/* TODO(4): Read the whole file into a heap buffer. Open with "rb", find the size with
 * fseek(SEEK_END) and ftell, go back with fseek(SEEK_SET), allocate size + 1 bytes, fread, and add a
 * '\0' after the data. Set *length to the size and return the buffer. On any failure free what you
 * allocated, close the file and return nullptr. Keep errno of the first failure. */
unsigned char *file_read_all(const char *path, size_t *length)
{
    (void)path;
    (void)length;
    return nullptr;
}

/* TODO(5): Write length bytes to path with "wb". Return true only if fopen, fwrite and fclose all
 * succeed. A failing fclose can mean that the data was not written to the disk. */
bool file_write_all(const char *path, const void *data, size_t length)
{
    (void)path;
    (void)data;
    (void)length;
    return false;
}
