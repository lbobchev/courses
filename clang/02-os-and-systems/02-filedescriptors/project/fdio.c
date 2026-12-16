#define _POSIX_C_SOURCE 200809L

#include "fdio.h"

#include <errno.h>
#include <fcntl.h>
#include <unistd.h>

/* TODO(1): read(2) that retries when a signal interrupts it (read returns -1 and errno is EINTR).
 * Return what read returns in every other case. */
ssize_t fd_read_retry(int fd, void *buf, size_t count)
{
    (void)fd;
    (void)buf;
    (void)count;
    return -1;
}

/* TODO(1): Write all count bytes. write(2) can write fewer bytes than you ask (a pipe is full, a
 * signal arrives). Loop: advance the pointer by the bytes written, retry on EINTR, stop on another
 * error. Return count on success and -1 on error. */
ssize_t fd_write_all(int fd, const void *buf, size_t count)
{
    (void)fd;
    (void)buf;
    (void)count;
    return -1;
}

/* TODO(2): Copy in_fd to every descriptor in out_fds until end of file (read returns 0).
 * Use a 4096-byte buffer, fd_read_retry and fd_write_all. Return 0 at end of file and -1 on any error. */
int tee_copy(int in_fd, const int out_fds[], size_t out_count)
{
    (void)in_fd;
    (void)out_fds;
    (void)out_count;
    return -1;
}

/* TODO(3): Make writes to target_fd go to the file `path`.
 *   1. open(path, flags | O_CLOEXEC, 0644). On failure return -1 and change nothing.
 *   2. Save the old target with fcntl(target_fd, F_DUPFD_CLOEXEC, 3). This gives a new descriptor
 *      number of 3 or more that points to the same file as target_fd.
 *   3. dup2(file_fd, target_fd) so target_fd now points to the file.
 *   4. close(file_fd). Store the saved descriptor in *saved_fd and return 0.
 * Close what you opened on every error path and keep the errno of the first error. */
int redirect_fd(int target_fd, const char *path, int flags, int *saved_fd)
{
    (void)target_fd;
    (void)path;
    (void)flags;
    (void)saved_fd;
    errno = ENOSYS;
    return -1;
}

/* TODO(3): Put the saved descriptor back with dup2(saved_fd, target_fd), then close(saved_fd).
 * Return 0 on success and -1 on error. */
int restore_fd(int target_fd, int saved_fd)
{
    (void)target_fd;
    (void)saved_fd;
    return -1;
}
