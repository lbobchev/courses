#define _POSIX_C_SOURCE 200809L

#include "../hexdump.h"

#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static int passed;
static int failed;

#define CHECK(cond)                                                         \
    do {                                                                    \
        if (cond) {                                                         \
            passed++;                                                       \
        } else {                                                            \
            failed++;                                                       \
            fprintf(stderr, "FAIL %s:%d: %s\n", __FILE__, __LINE__, #cond); \
        }                                                                   \
    } while (0)

#define REQUIRE(cond)                                                       \
    do {                                                                    \
        if (cond) {                                                         \
            passed++;                                                       \
        } else {                                                            \
            failed++;                                                       \
            fprintf(stderr, "FAIL %s:%d: %s\n", __FILE__, __LINE__, #cond); \
            return;                                                         \
        }                                                                   \
    } while (0)

static const char *TMP_PATH = "test_hexdump_tmp.bin";

static void test_format_full_line(void)
{
    const unsigned char bytes[16] = "ABCDEFGH\x01\x7f IJKLM";
    char line[128] = {};
    size_t n = hexdump_format_line(line, sizeof line, 0x10, bytes, 16);
    CHECK(strcmp(line,
                 "00000010  41 42 43 44 45 46 47 48  01 7f 20 49 4a 4b 4c 4d  |ABCDEFGH.. IJKLM|") == 0);
    CHECK(n == strlen(line));
    CHECK(n == 78);
}

static void test_format_short_line(void)
{
    const unsigned char bytes[] = "Hello, C!\n";
    char line[128] = {};
    size_t n = hexdump_format_line(line, sizeof line, 0, bytes, 10);
    CHECK(strcmp(line,
                 "00000000  48 65 6c 6c 6f 2c 20 43  21 0a                    |Hello, C!.      |") == 0);
    CHECK(n == 78);
}

static void test_format_edge_cases(void)
{
    char line[128] = {};
    const unsigned char one[] = {0xFF};
    size_t n = hexdump_format_line(line, sizeof line, 0xABCDEF01ul, one, 1);
    CHECK(strncmp(line, "abcdef01  ff ", 13) == 0);
    CHECK(n > 0 && line[n - 1] == '|');
    CHECK(strstr(line, "|.") != nullptr);

    char small[10] = {};
    n = hexdump_format_line(small, sizeof small, 0, one, 1);
    CHECK(n == 78);
    CHECK(strlen(small) == 9);
}

static void test_stream_lines_and_offsets(void)
{
    FILE *in = tmpfile();
    FILE *out = tmpfile();
    REQUIRE(in != nullptr && out != nullptr);
    unsigned char data[40];
    for (size_t i = 0; i < sizeof data; i++) {
        data[i] = (unsigned char)('a' + i % 26);
    }
    CHECK(fwrite(data, 1, sizeof data, in) == sizeof data);
    rewind(in);

    CHECK(hexdump_stream(in, out) == 0);
    rewind(out);
    char l1[128] = {}, l2[128] = {}, l3[128] = {}, l4[128] = {};
    CHECK(fgets(l1, sizeof l1, out) != nullptr);
    CHECK(fgets(l2, sizeof l2, out) != nullptr);
    CHECK(fgets(l3, sizeof l3, out) != nullptr);
    CHECK(fgets(l4, sizeof l4, out) == nullptr);
    CHECK(strncmp(l1, "00000000  61 62", 14) == 0);
    CHECK(strncmp(l2, "00000010  71 72", 14) == 0);
    CHECK(strncmp(l3, "00000020  67 68 69 6a 6b 6c 6d 6e", 32) == 0);
    CHECK(strlen(l1) == 79);
    CHECK(strlen(l3) == 79);
    fclose(in);
    fclose(out);
}

static void test_stream_empty(void)
{
    FILE *in = tmpfile();
    FILE *out = tmpfile();
    REQUIRE(in != nullptr && out != nullptr);
    CHECK(hexdump_stream(in, out) == 0);
    rewind(out);
    CHECK(fgetc(out) == EOF);
    fclose(in);
    fclose(out);
}

static void test_stream_binary_zero_bytes(void)
{
    FILE *in = tmpfile();
    FILE *out = tmpfile();
    REQUIRE(in != nullptr && out != nullptr);
    const unsigned char data[] = {0, 0, 0, 0, '\n', '\r', 0x1A, 0};
    CHECK(fwrite(data, 1, sizeof data, in) == sizeof data);
    rewind(in);
    CHECK(hexdump_stream(in, out) == 0);
    rewind(out);
    char line[128] = {};
    REQUIRE(fgets(line, sizeof line, out) != nullptr);
    CHECK(strncmp(line, "00000000  00 00 00 00 0a 0d 1a 00 ", 33) == 0);
    fclose(in);
    fclose(out);
}

static void test_stream_read_error(void)
{
    FILE *in = tmpfile();
    FILE *out = tmpfile();
    REQUIRE(in != nullptr && out != nullptr);
    FILE *write_only = fopen(TMP_PATH, "wb");
    REQUIRE(write_only != nullptr);
    CHECK(hexdump_stream(write_only, out) == -1);
    fclose(write_only);
    remove(TMP_PATH);
    fclose(in);
    fclose(out);
}

static void test_file(void)
{
    const unsigned char data[] = "0123456789abcdefXYZ";
    FILE *f = fopen(TMP_PATH, "wb");
    REQUIRE(f != nullptr);
    CHECK(fwrite(data, 1, sizeof data - 1, f) == sizeof data - 1);
    fclose(f);

    FILE *out = tmpfile();
    REQUIRE(out != nullptr);
    CHECK(hexdump_file(TMP_PATH, out) == 0);
    rewind(out);
    char line[128] = {};
    CHECK(fgets(line, sizeof line, out) != nullptr);
    CHECK(strstr(line, "|0123456789abcdef|") != nullptr);
    CHECK(fgets(line, sizeof line, out) != nullptr);
    CHECK(strstr(line, "00000010  58 59 5a") == line);
    CHECK(fgets(line, sizeof line, out) == nullptr);

    errno = 0;
    CHECK(hexdump_file("no/such/file.bin", out) == -1);
    CHECK(errno == ENOENT);
    fclose(out);
    remove(TMP_PATH);
}

static void test_read_all(void)
{
    const unsigned char data[] = {'a', 'b', 0, 'c', 0xFF};
    FILE *f = fopen(TMP_PATH, "wb");
    REQUIRE(f != nullptr);
    CHECK(fwrite(data, 1, sizeof data, f) == sizeof data);
    fclose(f);

    size_t length = 99;
    unsigned char *buf = file_read_all(TMP_PATH, &length);
    REQUIRE(buf != nullptr);
    CHECK(length == 5);
    CHECK(memcmp(buf, data, sizeof data) == 0);
    CHECK(buf[5] == '\0');
    free(buf);

    f = fopen(TMP_PATH, "wb");
    REQUIRE(f != nullptr);
    fclose(f);
    buf = file_read_all(TMP_PATH, &length);
    REQUIRE(buf != nullptr);
    CHECK(length == 0);
    CHECK(buf[0] == '\0');
    free(buf);

    errno = 0;
    CHECK(file_read_all("no/such/file.bin", &length) == nullptr);
    CHECK(errno == ENOENT);
    remove(TMP_PATH);
}

static void test_write_all(void)
{
    const unsigned char data[] = {1, 2, 3, 0, 4, '\n', '\r'};
    CHECK(file_write_all(TMP_PATH, data, sizeof data));
    size_t length = 0;
    unsigned char *buf = file_read_all(TMP_PATH, &length);
    REQUIRE(buf != nullptr);
    CHECK(length == sizeof data);
    CHECK(memcmp(buf, data, sizeof data) == 0);
    free(buf);

    CHECK(file_write_all(TMP_PATH, "", 0));
    buf = file_read_all(TMP_PATH, &length);
    REQUIRE(buf != nullptr);
    CHECK(length == 0);
    free(buf);

    CHECK(!file_write_all("no/such/dir/file.bin", data, sizeof data));
    remove(TMP_PATH);
}

int main(void)
{
    test_format_full_line();
    test_format_short_line();
    test_format_edge_cases();
    test_stream_lines_and_offsets();
    test_stream_empty();
    test_stream_binary_zero_bytes();
    test_stream_read_error();
    test_file();
    test_read_all();
    test_write_all();
    printf("%d passed, %d failed\n", passed, failed);
    return failed == 0 ? 0 : 1;
}
