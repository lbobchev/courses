#define _POSIX_C_SOURCE 200809L

#include "fdio.h"

#include <errno.h>
#include <fcntl.h>
#include <unistd.h>

ssize_t fd_read_retry(int fd, void *buf, size_t count)
{
    ssize_t n;
    do {
        n = read(fd, buf, count);
    } while (n == -1 && errno == EINTR);
    return n;
}

ssize_t fd_write_all(int fd, const void *buf, size_t count)
{
    const char *p = buf;
    size_t remaining = count;
    while (remaining > 0) {
        ssize_t n = write(fd, p, remaining);
        if (n == -1) {
            if (errno == EINTR) {
                continue;
            }
            return -1;
        }
        p += n;
        remaining -= (size_t)n;
    }
    return (ssize_t)count;
}

int tee_copy(int in_fd, const int out_fds[], size_t out_count)
{
    char buffer[4096];
    for (;;) {
        ssize_t n = fd_read_retry(in_fd, buffer, sizeof buffer);
        if (n == -1) {
            return -1;
        }
        if (n == 0) {
            return 0;
        }
        for (size_t i = 0; i < out_count; i++) {
            if (fd_write_all(out_fds[i], buffer, (size_t)n) == -1) {
                return -1;
            }
        }
    }
}

int redirect_fd(int target_fd, const char *path, int flags, int *saved_fd)
{
    int file_fd = open(path, flags | O_CLOEXEC, 0644);
    if (file_fd == -1) {
        return -1;
    }
    int saved = fcntl(target_fd, F_DUPFD_CLOEXEC, 3);
    if (saved == -1) {
        int err = errno;
        close(file_fd);
        errno = err;
        return -1;
    }
    if (dup2(file_fd, target_fd) == -1) {
        int err = errno;
        close(file_fd);
        close(saved);
        errno = err;
        return -1;
    }
    close(file_fd);
    *saved_fd = saved;
    return 0;
}

int restore_fd(int target_fd, int saved_fd)
{
    if (dup2(saved_fd, target_fd) == -1) {
        return -1;
    }
    return close(saved_fd);
}
