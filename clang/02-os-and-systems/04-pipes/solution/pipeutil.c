#define _GNU_SOURCE

#include "pipeutil.h"

#include <ctype.h>
#include <errno.h>
#include <fcntl.h>
#include <signal.h>
#include <string.h>
#include <sys/wait.h>
#include <unistd.h>

static int write_all(int fd, const char *data, size_t count)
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

static int wait_for(pid_t pid, int *wait_status)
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

static void close_all(const int fds[], size_t count)
{
    for (size_t i = 0; i < count; i++) {
        close(fds[i]);
    }
}

static pid_t spawn_child(char *const argv[], int in_fd, int out_fd, const int close_fds[],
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

int pp_read_all(int fd, char *buf, size_t size, size_t *len)
{
    size_t total = 0;
    size_t stored = 0;
    char chunk[4096];
    for (;;) {
        ssize_t n = read(fd, chunk, sizeof chunk);
        if (n == -1) {
            if (errno == EINTR) {
                continue;
            }
            return -1;
        }
        if (n == 0) {
            break;
        }
        total += (size_t)n;
        if (size > 0 && stored < size - 1) {
            size_t room = size - 1 - stored;
            size_t take = (size_t)n < room ? (size_t)n : room;
            memcpy(buf + stored, chunk, take);
            stored += take;
        }
    }
    if (size > 0) {
        buf[stored] = '\0';
    }
    *len = total;
    return 0;
}

int pp_capture(char *const argv[], char *buf, size_t size, size_t *len, int *wait_status)
{
    int fds[2];
    if (pipe(fds) == -1) {
        return -1;
    }
    pid_t pid = spawn_child(argv, -1, fds[1], fds, 2);
    if (pid == -1) {
        int saved = errno;
        close_all(fds, 2);
        errno = saved;
        return -1;
    }
    close(fds[1]);
    int read_result = pp_read_all(fds[0], buf, size, len);
    int saved = errno;
    close(fds[0]);
    int wait_result = wait_for(pid, wait_status);
    if (read_result == -1) {
        errno = saved;
        return -1;
    }
    return wait_result;
}

int pp_pipeline(char *const left[], char *const right[], char *buf, size_t size, size_t *len,
                int *left_status, int *right_status)
{
    int between[2];
    int result[2];
    if (pipe(between) == -1) {
        return -1;
    }
    if (pipe(result) == -1) {
        int saved = errno;
        close_all(between, 2);
        errno = saved;
        return -1;
    }
    const int all[] = {between[0], between[1], result[0], result[1]};

    pid_t left_pid = spawn_child(left, -1, between[1], all, 4);
    pid_t right_pid = left_pid == -1 ? -1 : spawn_child(right, between[0], result[1], all, 4);
    int saved = errno;
    close(between[0]);
    close(between[1]);
    close(result[1]);
    if (left_pid == -1 || right_pid == -1) {
        close(result[0]);
        if (left_pid != -1) {
            (void)wait_for(left_pid, left_status);
        }
        errno = saved;
        return -1;
    }

    int read_result = pp_read_all(result[0], buf, size, len);
    saved = errno;
    close(result[0]);
    int left_result = wait_for(left_pid, left_status);
    int right_result = wait_for(right_pid, right_status);
    if (read_result == -1) {
        errno = saved;
        return -1;
    }
    return left_result == 0 && right_result == 0 ? 0 : -1;
}

static void pingpong_child(int in_fd, int out_fd)
{
    char text[256];
    size_t used = 0;
    for (;;) {
        ssize_t n = read(in_fd, text + used, sizeof text - used);
        if (n == -1 && errno == EINTR) {
            continue;
        }
        if (n <= 0) {
            break;
        }
        used += (size_t)n;
        if (used == sizeof text) {
            break;
        }
    }
    for (size_t i = 0; i < used; i++) {
        text[i] = (char)toupper((unsigned char)text[i]);
    }
    int status = write_all(out_fd, text, used) == 0 ? 0 : 1;
    close(in_fd);
    close(out_fd);
    _exit(status);
}

ssize_t pp_pingpong(const char *message, char *reply, size_t size)
{
    size_t message_len = strlen(message);
    if (message_len > 255) {
        errno = EMSGSIZE;
        return -1;
    }
    int to_child[2];
    int to_parent[2];
    if (pipe(to_child) == -1) {
        return -1;
    }
    if (pipe(to_parent) == -1) {
        int saved = errno;
        close_all(to_child, 2);
        errno = saved;
        return -1;
    }
    pid_t pid = fork();
    if (pid == -1) {
        int saved = errno;
        close_all(to_child, 2);
        close_all(to_parent, 2);
        errno = saved;
        return -1;
    }
    if (pid == 0) {
        close(to_child[1]);
        close(to_parent[0]);
        pingpong_child(to_child[0], to_parent[1]);
    }
    close(to_child[0]);
    close(to_parent[1]);

    int write_result = write_all(to_child[1], message, message_len);
    int saved = errno;
    close(to_child[1]);
    size_t reply_len = 0;
    int read_result = write_result == 0 ? pp_read_all(to_parent[0], reply, size, &reply_len) : -1;
    if (read_result == -1 && write_result == 0) {
        saved = errno;
    }
    close(to_parent[0]);
    int status;
    int wait_result = wait_for(pid, &status);
    if (write_result == -1 || read_result == -1) {
        errno = saved;
        return -1;
    }
    if (wait_result == -1 || !WIFEXITED(status) || WEXITSTATUS(status) != 0) {
        errno = EIO;
        return -1;
    }
    return (ssize_t)reply_len;
}

int pp_capacity(size_t *capacity)
{
    int fds[2];
    if (pipe(fds) == -1) {
        return -1;
    }
    int flags = fcntl(fds[1], F_GETFL);
    if (flags == -1 || fcntl(fds[1], F_SETFL, flags | O_NONBLOCK) == -1) {
        int saved = errno;
        close_all(fds, 2);
        errno = saved;
        return -1;
    }
    size_t count = 0;
    for (;;) {
        ssize_t n = write(fds[1], "x", 1);
        if (n == 1) {
            count++;
            continue;
        }
        if (n == -1 && errno == EINTR) {
            continue;
        }
        if (n == -1 && errno == EAGAIN) {
            break;
        }
        int saved = errno;
        close_all(fds, 2);
        errno = saved;
        return -1;
    }
    close_all(fds, 2);
    *capacity = count;
    return 0;
}

int pp_write_closed(void)
{
    int fds[2];
    if (pipe(fds) == -1) {
        return -1;
    }
    close(fds[0]);

    struct sigaction ignore = {.sa_handler = SIG_IGN};
    sigemptyset(&ignore.sa_mask);
    struct sigaction old;
    sigaction(SIGPIPE, &ignore, &old);
    ssize_t n = write(fds[1], "x", 1);
    int result = n == -1 ? errno : 0;
    sigaction(SIGPIPE, &old, nullptr);
    close(fds[1]);
    return result;
}
