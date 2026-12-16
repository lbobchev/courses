#include "../pathutil.h"

#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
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

static void test_decode(void)
{
    char out[16];
    CHECK(url_decode("/a%20b", out, sizeof out) == 0 && strcmp(out, "/a b") == 0);
    CHECK(url_decode("%2e%2E/x", out, sizeof out) == 0 && strcmp(out, "../x") == 0);
    CHECK(url_decode("plain", out, sizeof out) == 0 && strcmp(out, "plain") == 0);
    CHECK(url_decode("%zz", out, sizeof out) != 0);
    CHECK(url_decode("%4", out, sizeof out) != 0);
    CHECK(url_decode("%", out, sizeof out) != 0);
    CHECK(url_decode("a%00b", out, sizeof out) != 0);
    CHECK(url_decode("0123456789abcdef", out, sizeof out) != 0);
    CHECK(url_decode("0123456789abcde", out, sizeof out) == 0);
    CHECK(url_decode(nullptr, out, sizeof out) != 0);
    CHECK(url_decode("a", out, 0) != 0);
}

static void put(const char *path, const char *text)
{
    FILE *f = fopen(path, "w");
    if (f) {
        fputs(text, f);
        fclose(f);
    }
}

static void test_open(bool use2)
{
    char tmpl[] = "/tmp/pathutil.XXXXXX";
    char *root = mkdtemp(tmpl);
    CHECK(root != nullptr);
    if (!root)
        return;
    char p[256];
    snprintf(p, sizeof p, "%s/box", root);
    mkdir(p, 0700);
    snprintf(p, sizeof p, "%s/box/sub", root);
    mkdir(p, 0700);
    snprintf(p, sizeof p, "%s/box/a.txt", root);
    put(p, "A");
    snprintf(p, sizeof p, "%s/box/sub/b.txt", root);
    put(p, "B");
    snprintf(p, sizeof p, "%s/secret.txt", root);
    put(p, "S");
    snprintf(p, sizeof p, "%s/box/link_out", root);
    CHECK(symlink("../secret.txt", p) == 0);
    snprintf(p, sizeof p, "%s/box/link_abs", root);
    CHECK(symlink("/etc/passwd", p) == 0);
    snprintf(p, sizeof p, "%s/box/link_in", root);
    CHECK(symlink("a.txt", p) == 0);
    snprintf(p, sizeof p, "%s/box/dir_out", root);
    CHECK(symlink("..", p) == 0);

    snprintf(p, sizeof p, "%s/box", root);
    int dfd = open(p, O_RDONLY | O_DIRECTORY);
    CHECK(dfd >= 0);

    char c;
    int fd = open_beneath(dfd, "a.txt", use2);
    CHECK(fd >= 0 && read(fd, &c, 1) == 1 && c == 'A');
    if (fd >= 0)
        close(fd);
    fd = open_beneath(dfd, "sub/b.txt", use2);
    CHECK(fd >= 0 && read(fd, &c, 1) == 1 && c == 'B');
    if (fd >= 0)
        close(fd);
    fd = open_beneath(dfd, "./sub//b.txt", use2);
    CHECK(fd >= 0);
    if (fd >= 0)
        close(fd);

    fd = open_beneath(dfd, "../secret.txt", use2);
    CHECK(fd < 0 && errno == EXDEV);
    fd = open_beneath(dfd, "sub/../../secret.txt", use2);
    CHECK(fd < 0);
    fd = open_beneath(dfd, "/etc/passwd", use2);
    CHECK(fd < 0);
    fd = open_beneath(dfd, "link_out", use2);
    CHECK(fd < 0);
    fd = open_beneath(dfd, "link_abs", use2);
    CHECK(fd < 0);
    fd = open_beneath(dfd, "link_in", use2);
    CHECK(fd < 0);
    fd = open_beneath(dfd, "dir_out/secret.txt", use2);
    CHECK(fd < 0);
    fd = open_beneath(dfd, "missing.txt", use2);
    CHECK(fd < 0 && errno == ENOENT);
    fd = open_beneath(dfd, "", use2);
    CHECK(fd < 0);
    fd = open_beneath(-1, "a.txt", use2);
    CHECK(fd < 0);

    close(dfd);
    char cmd[300];
    snprintf(cmd, sizeof cmd, "rm -rf %s", root);
    if (system(cmd) != 0)
        failed++;
}

int main(void)
{
    test_decode();
    test_open(false);
    if (openat2_available())
        test_open(true);
    else
        puts("SKIP: openat2 not available");
    printf("%d passed, %d failed\n", passed, failed);
    return failed != 0;
}
