#include "../safe_input.h"

#include <stdio.h>
#include <string.h>
#include <unistd.h>

static int passed;
static int failed;

#define CHECK(cond)                                                    \
    do {                                                               \
        if (cond) {                                                    \
            passed++;                                                  \
        } else {                                                       \
            failed++;                                                  \
            printf("FAIL %s:%d: %s\n", __FILE__, __LINE__, #cond);     \
        }                                                              \
    } while (0)

static ssize_t read_from(const char *data, size_t len, char *buf, size_t size)
{
    int p[2];
    if (pipe(p) != 0)
        return -2;
    if (write(p[1], data, len) != (ssize_t)len)
        return -2;
    close(p[1]);
    ssize_t n = read_input(p[0], buf, size);
    close(p[0]);
    return n;
}

int main(void)
{
    char buf[16];
    memset(buf, 'x', sizeof buf);
    CHECK(read_from("hello", 5, buf, sizeof buf) == 5);
    CHECK(strcmp(buf, "hello") == 0);

    char big[200];
    memset(big, 'A', sizeof big);
    char guard[32];
    memset(guard, 'g', sizeof guard);
    char dst[16];
    ssize_t n = read_from(big, sizeof big, dst, sizeof dst);
    CHECK(n == 15);
    CHECK(dst[15] == '\0' && strlen(dst) == 15);
    CHECK(guard[0] == 'g' && guard[31] == 'g');

    CHECK(read_input(0, nullptr, 8) == -1);
    CHECK(read_input(0, buf, 0) == -1);
    CHECK(read_input(-1, buf, sizeof buf) == -1);

    char out[16];
    CHECK(format_input(out, sizeof out, "short") == 0);
    CHECK(strcmp(out, "Input: short") == 0);
    CHECK(format_input(out, sizeof out, "this text is far too long") == -1);
    CHECK(strlen(out) < sizeof out);
    CHECK(format_input(out, 0, "a") == -1);
    CHECK(format_input(out, sizeof out, nullptr) == -1);

    printf("%d passed, %d failed\n", passed, failed);
    return failed != 0;
}
