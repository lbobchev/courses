#define _GNU_SOURCE

#include "pipeutil.h"

#include <ctype.h>
#include <errno.h>
#include <fcntl.h>
#include <signal.h>
#include <string.h>
#include <sys/wait.h>
#include <unistd.h>

/* Given helpers: write all bytes, wait for one child, close many descriptors, start a child. */
[[maybe_unused]] static int write_all(int fd, const char *data, size_t count)
{
    while (count > 0) {
        ssize_t n = write(fd, data, count);
        if (n == -1) {
            if (errno == EINTR) {
                continue;
            }
            return -1;
        }
        data += n;
        count -= (size_t)n;
    }
    return 0;
}

[[maybe_unused]] static int wait_for(pid_t pid, int *wait_status)
{
    for (;;) {
        pid_t result = waitpid(pid, wait_status, 0);
        if (result == pid) {
            return 0;
        }
        if (result == -1 && errno != EINTR) {
            return -1;
        }
    }
}

[[maybe_unused]] static void close_all(const int fds[], size_t count)
{
    for (size_t i = 0; i < count; i++) {
        close(fds[i]);
    }
}

/* Given: fork. The child connects in_fd to stdin and out_fd to stdout (a negative value means
 * no change), closes every descriptor in close_fds, runs the program and exits with 127 if exec fails. */
[[maybe_unused]] static pid_t spawn_child(char *const argv[], int in_fd, int out_fd, const int close_fds[],
                         size_t close_count)
{
    pid_t pid = fork();
    if (pid != 0) {
        return pid;
    }
    if (in_fd >= 0 && dup2(in_fd, STDIN_FILENO) == -1) {
        _exit(126);
    }
    if (out_fd >= 0 && dup2(out_fd, STDOUT_FILENO) == -1) {
        _exit(126);
    }
    close_all(close_fds, close_count);
    execvp(argv[0], argv);
    _exit(127);
}

/* TODO(1): Read fd until end of file (read returns 0).
 *   - Retry on EINTR. Return -1 on another error.
 *   - Keep at most size - 1 bytes in buf and end them with '\0'. If size is 0, store nothing.
 *   - Keep reading after buf is full, so the writer never blocks.
 *   - Store the total number of bytes that were read in *len. Return 0. */
int pp_read_all(int fd, char *buf, size_t size, size_t *len)
{
    (void)fd;
    (void)buf;
    (void)size;
    (void)len;
    return -1;
}

/* TODO(2): Run argv and capture what it writes to standard output.
 *   1. pipe(fds). 2. spawn_child(argv, -1, fds[1], fds, 2). 3. In the parent close fds[1] at once.
 *   4. pp_read_all on fds[0]. 5. close fds[0]. 6. wait_for the child and store the status.
 * Return 0 on success and -1 on error, with errno from the first error. Close every descriptor on every path. */
int pp_capture(char *const argv[], char *buf, size_t size, size_t *len, int *wait_status)
{
    (void)argv;
    (void)buf;
    (void)size;
    (void)len;
    (void)wait_status;
    return -1;
}

/* TODO(3): Run `left | right` and capture the standard output of right.
 *   - Make two pipes: one between the commands, one from right to the parent.
 *   - Start both children with spawn_child. Pass all four descriptors as close_fds.
 *   - The parent must close its copy of every end it does not use BEFORE it reads. If it keeps the
 *     write end of the first pipe, right never sees end of file and the call hangs.
 *   - Read with pp_read_all, then wait for both children and store both statuses.
 * Return 0 on success (also when a command fails to start: the status shows 127) and -1 on error. */
int pp_pipeline(char *const left[], char *const right[], char *buf, size_t size, size_t *len,
                int *left_status, int *right_status)
{
    (void)left;
    (void)right;
    (void)buf;
    (void)size;
    (void)len;
    (void)left_status;
    (void)right_status;
    return -1;
}

/* TODO(4): Send `message` to a child process and read the answer.
 *   - If message is longer than 255 bytes fail with errno EMSGSIZE.
 *   - Make two pipes: to_child and to_parent. Fork (no exec).
 *   - Child: close the ends it does not use. Read from to_child until end of file (at most 256 bytes),
 *     change every letter to upper case with toupper, write the result to to_parent, close, _exit(0).
 *   - Parent: close the ends it does not use, write the message, close the write end (this is the end
 *     of file for the child), pp_read_all the reply, close, wait for the child.
 * Return the number of bytes in the reply (not the stored bytes), or -1 on error. */
ssize_t pp_pingpong(const char *message, char *reply, size_t size)
{
    (void)message;
    (void)reply;
    (void)size;
    return -1;
}

/* TODO(5): Measure the capacity of a pipe.
 *   - Make a pipe. Set O_NONBLOCK on the write end with fcntl(F_GETFL) and fcntl(F_SETFL).
 *   - Write one byte at a time until write fails with EAGAIN. Count the bytes that were accepted.
 *   - Close both ends, store the count in *capacity, return 0. Return -1 on any other error. */
int pp_capacity(size_t *capacity)
{
    (void)capacity;
    return -1;
}

/* TODO(6): Show EPIPE.
 *   - Make a pipe and close the read end.
 *   - Set SIGPIPE to SIG_IGN with sigaction and keep the old action.
 *   - write one byte to the write end. It fails. Remember errno.
 *   - Restore the old SIGPIPE action and close the write end.
 * Return the errno value (EPIPE), 0 if the write worked, or -1 if pipe failed. */
int pp_write_closed(void)
{
    return -1;
}
