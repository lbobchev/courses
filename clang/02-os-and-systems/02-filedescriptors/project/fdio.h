#ifndef FDIO_H
#define FDIO_H

#include <stddef.h>
#include <sys/types.h>

ssize_t fd_read_retry(int fd, void *buf, size_t count);
ssize_t fd_write_all(int fd, const void *buf, size_t count);
[[nodiscard]] int tee_copy(int in_fd, const int out_fds[], size_t out_count);
[[nodiscard]] int redirect_fd(int target_fd, const char *path, int flags, int *saved_fd);
[[nodiscard]] int restore_fd(int target_fd, int saved_fd);

#endif
