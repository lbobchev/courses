#include "pathutil.h"

#include <errno.h>
#include <fcntl.h>
#include <linux/openat2.h>
#include <string.h>
#include <sys/syscall.h>
#include <unistd.h>

static int hex_value(char c)
{
    if (c >= '0' && c <= '9')
        return c - '0';
    if (c >= 'a' && c <= 'f')
        return c - 'a' + 10;
    if (c >= 'A' && c <= 'F')
        return c - 'A' + 10;
    return -1;
}

int url_decode(const char *in, char *out, size_t out_size)
{
    if (!in || !out || out_size == 0)
        return -1;
    size_t o = 0;
    for (size_t i = 0; in[i] != '\0'; i++) {
        char c = in[i];
        if (c == '%') {
            int hi = hex_value(in[i + 1]);
            int lo = hi < 0 ? -1 : hex_value(in[i + 2]);
            if (hi < 0 || lo < 0)
                return -1;
            c = (char)(hi * 16 + lo);
            if (c == '\0')
                return -1;
            i += 2;
        }
        if (o + 1 >= out_size)
            return -1;
        out[o++] = c;
    }
    out[o] = '\0';
    return 0;
}

static int sys_openat2(int dirfd, const char *path, const struct open_how *how)
{
    return (int)syscall(SYS_openat2, dirfd, path, how, sizeof *how);
}

bool openat2_available(void)
{
    struct open_how how = {.flags = O_RDONLY | O_CLOEXEC, .resolve = RESOLVE_BENEATH};
    int fd = sys_openat2(AT_FDCWD, ".", &how);
    if (fd < 0)
        return errno != ENOSYS && errno != EPERM;
    close(fd);
    return true;
}

static int open_walk(int dirfd, const char *rel)
{
    char copy[4096];
    if (strlen(rel) >= sizeof copy) {
        errno = ENAMETOOLONG;
        return -1;
    }
    strcpy(copy, rel);

    int cur = fcntl(dirfd, F_DUPFD_CLOEXEC, 0);
    if (cur < 0)
        return -1;

    char *save = nullptr;
    char *part = strtok_r(copy, "/", &save);
    if (!part) {
        close(cur);
        errno = EINVAL;
        return -1;
    }
    while (part) {
        char *next = strtok_r(nullptr, "/", &save);
        if (strcmp(part, "..") == 0) {
            close(cur);
            errno = EXDEV;
            return -1;
        }
        if (strcmp(part, ".") != 0) {
            int flags = O_RDONLY | O_CLOEXEC | O_NOFOLLOW | (next ? O_DIRECTORY : 0);
            int fd = openat(cur, part, flags);
            int saved = errno;
            close(cur);
            if (fd < 0) {
                errno = saved;
                return -1;
            }
            cur = fd;
        }
        part = next;
    }
    return cur;
}

int open_beneath(int dirfd, const char *rel, bool allow_openat2)
{
    if (dirfd < 0 || !rel || rel[0] == '\0' || rel[0] == '/') {
        errno = EINVAL;
        return -1;
    }
    if (allow_openat2) {
        struct open_how how = {
            .flags = O_RDONLY | O_CLOEXEC | O_NOFOLLOW,
            .resolve = RESOLVE_BENEATH | RESOLVE_NO_MAGICLINKS,
        };
        int fd = sys_openat2(dirfd, rel, &how);
        if (fd >= 0 || errno != ENOSYS)
            return fd;
    }
    return open_walk(dirfd, rel);
}
