#define _GNU_SOURCE

#include "../pipeutil.h"

#include <dirent.h>
#include <errno.h>
#include <fcntl.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/wait.h>
#include <unistd.h>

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

static int count_open_fds(void)
{
    DIR *dir = opendir("/proc/self/fd");
    int count = 0;
    if (dir == nullptr) {
        return -1;
    }
    while (readdir(dir) != nullptr) {
        count++;
    }
    closedir(dir);
    return count;
}

static bool no_children_left(void)
{
    errno = 0;
    return waitpid(-1, nullptr, WNOHANG) == -1 && errno == ECHILD;
}

static void test_read_all(void)
{
    int fds[2];
    CHECK(pipe(fds) == 0);
    CHECK(write(fds[1], "hello world", 11) == 11);
    close(fds[1]);
    char buf[64];
    size_t len = 99;
    CHECK(pp_read_all(fds[0], buf, sizeof buf, &len) == 0);
    CHECK(len == 11);
    CHECK(strcmp(buf, "hello world") == 0);
    close(fds[0]);

    CHECK(pipe(fds) == 0);
    CHECK(write(fds[1], "0123456789", 10) == 10);
    close(fds[1]);
    char small[5];
    CHECK(pp_read_all(fds[0], small, sizeof small, &len) == 0);
    CHECK(len == 10);
    CHECK(strcmp(small, "0123") == 0);
    close(fds[0]);

    CHECK(pipe(fds) == 0);
    close(fds[1]);
    memset(buf, 'z', sizeof buf);
    CHECK(pp_read_all(fds[0], buf, sizeof buf, &len) == 0);
    CHECK(len == 0 && buf[0] == '\0');
    close(fds[0]);

    errno = 0;
    CHECK(pp_read_all(-1, buf, sizeof buf, &len) == -1);
    CHECK(errno == EBADF);
}

static void test_capture(void)
{
    char buf[128];
    size_t len = 0;
    int status = -1;
    char *echo[] = {"echo", "hello", "pipes", nullptr};
    CHECK(pp_capture(echo, buf, sizeof buf, &len, &status) == 0);
    CHECK(strcmp(buf, "hello pipes\n") == 0);
    CHECK(len == 12);
    CHECK(WIFEXITED(status) && WEXITSTATUS(status) == 0);

    char *failing[] = {"sh", "-c", "echo partial; exit 3", nullptr};
    CHECK(pp_capture(failing, buf, sizeof buf, &len, &status) == 0);
    CHECK(strcmp(buf, "partial\n") == 0);
    CHECK(WIFEXITED(status) && WEXITSTATUS(status) == 3);

    char *quiet[] = {"true", nullptr};
    CHECK(pp_capture(quiet, buf, sizeof buf, &len, &status) == 0);
    CHECK(len == 0 && buf[0] == '\0');

    char *missing[] = {"no-such-command-xyz", nullptr};
    CHECK(pp_capture(missing, buf, sizeof buf, &len, &status) == 0);
    CHECK(WIFEXITED(status) && WEXITSTATUS(status) == 127);

    char *killed[] = {"sh", "-c", "kill -KILL $$", nullptr};
    CHECK(pp_capture(killed, buf, sizeof buf, &len, &status) == 0);
    CHECK(WIFSIGNALED(status) && WTERMSIG(status) == SIGKILL);

    char *err_only[] = {"sh", "-c", "exec 2>/dev/null; echo to-stderr >&2", nullptr};
    CHECK(pp_capture(err_only, buf, sizeof buf, &len, &status) == 0);
    CHECK(len == 0);

    char *reads_stdin[] = {"sh", "-c", "echo ok", nullptr};
    CHECK(pp_capture(reads_stdin, buf, sizeof buf, &len, &status) == 0);
    CHECK(strcmp(buf, "ok\n") == 0);
    CHECK(no_children_left());
}

static void test_capture_large_output(void)
{
    char buf[100];
    size_t len = 0;
    int status = -1;
    char *big[] = {"sh", "-c", "head -c 300000 /dev/zero | tr '\\0' 'a'", nullptr};
    CHECK(pp_capture(big, buf, sizeof buf, &len, &status) == 0);
    CHECK(len == 300000);
    CHECK(strlen(buf) == 99);
    CHECK(buf[0] == 'a' && buf[98] == 'a');
    CHECK(WIFEXITED(status) && WEXITSTATUS(status) == 0);

    char *tiny_buffer_cmd[] = {"echo", "abc", nullptr};
    char one[1] = {'x'};
    CHECK(pp_capture(tiny_buffer_cmd, one, sizeof one, &len, &status) == 0);
    CHECK(len == 4 && one[0] == '\0');
    CHECK(no_children_left());
}

static void test_capture_leaks_nothing(void)
{
    int before = count_open_fds();
    char buf[64];
    size_t len;
    int status;
    char *echo[] = {"echo", "x", nullptr};
    for (int i = 0; i < 50; i++) {
        CHECK(pp_capture(echo, buf, sizeof buf, &len, &status) == 0);
    }
    CHECK(count_open_fds() == before);
    CHECK(no_children_left());
}

static void test_pipeline(void)
{
    char buf[256];
    size_t len = 0;
    int left_status = -1;
    int right_status = -1;

    char *left[] = {"printf", "b\\na\\nc\\n", nullptr};
    char *right[] = {"sort", nullptr};
    CHECK(pp_pipeline(left, right, buf, sizeof buf, &len, &left_status, &right_status) == 0);
    CHECK(strcmp(buf, "a\nb\nc\n") == 0);
    CHECK(WIFEXITED(left_status) && WEXITSTATUS(left_status) == 0);
    CHECK(WIFEXITED(right_status) && WEXITSTATUS(right_status) == 0);

    char *seq[] = {"seq", "1", "50000", nullptr};
    char *count[] = {"wc", "-l", nullptr};
    CHECK(pp_pipeline(seq, count, buf, sizeof buf, &len, &left_status, &right_status) == 0);
    CHECK(atoi(buf) == 50000);

    char *infinite[] = {"seq", "1", "1000000", nullptr};
    char *first[] = {"head", "-n", "1", nullptr};
    CHECK(pp_pipeline(infinite, first, buf, sizeof buf, &len, &left_status, &right_status) == 0);
    CHECK(strcmp(buf, "1\n") == 0);
    CHECK(WIFEXITED(right_status) && WEXITSTATUS(right_status) == 0);
    CHECK(WIFSIGNALED(left_status) && WTERMSIG(left_status) == SIGPIPE);

    char *bad_right[] = {"no-such-command-xyz", nullptr};
    CHECK(pp_pipeline(left, bad_right, buf, sizeof buf, &len, &left_status, &right_status) == 0);
    CHECK(WIFEXITED(right_status) && WEXITSTATUS(right_status) == 127);
    CHECK(len == 0);

    char *rev[] = {"rev", nullptr};
    char *upper[] = {"tr", "a-z", "A-Z", nullptr};
    char *say[] = {"echo", "abc", nullptr};
    CHECK(pp_pipeline(say, rev, buf, sizeof buf, &len, &left_status, &right_status) == 0);
    CHECK(strcmp(buf, "cba\n") == 0);
    CHECK(pp_pipeline(say, upper, buf, sizeof buf, &len, &left_status, &right_status) == 0);
    CHECK(strcmp(buf, "ABC\n") == 0);
    CHECK(no_children_left());
}

static void test_pipeline_leaks_nothing(void)
{
    int before = count_open_fds();
    char buf[64];
    size_t len;
    int left_status;
    int right_status;
    char *left[] = {"echo", "x", nullptr};
    char *right[] = {"cat", nullptr};
    for (int i = 0; i < 30; i++) {
        CHECK(pp_pipeline(left, right, buf, sizeof buf, &len, &left_status, &right_status) == 0);
    }
    CHECK(count_open_fds() == before);
    CHECK(no_children_left());
}

static void test_pingpong(void)
{
    char reply[300];
    CHECK(pp_pingpong("ping", reply, sizeof reply) == 4);
    CHECK(strcmp(reply, "PING") == 0);
    CHECK(pp_pingpong("Hello, Pipes 123", reply, sizeof reply) == 16);
    CHECK(strcmp(reply, "HELLO, PIPES 123") == 0);
    CHECK(pp_pingpong("", reply, sizeof reply) == 0);
    CHECK(reply[0] == '\0');

    char text[256];
    memset(text, 'q', 255);
    text[255] = '\0';
    CHECK(pp_pingpong(text, reply, sizeof reply) == 255);
    CHECK(reply[0] == 'Q' && reply[254] == 'Q' && reply[255] == '\0');

    char too_long[300];
    memset(too_long, 'q', sizeof too_long - 1);
    too_long[sizeof too_long - 1] = '\0';
    errno = 0;
    CHECK(pp_pingpong(too_long, reply, sizeof reply) == -1);
    CHECK(errno == EMSGSIZE);

    char small[4];
    CHECK(pp_pingpong("abcdefgh", small, sizeof small) == 8);
    CHECK(strcmp(small, "ABC") == 0);

    int before = count_open_fds();
    for (int i = 0; i < 30; i++) {
        CHECK(pp_pingpong("again", reply, sizeof reply) == 5);
    }
    CHECK(count_open_fds() == before);
    CHECK(no_children_left());
}

static void test_capacity(void)
{
    size_t capacity = 0;
    CHECK(pp_capacity(&capacity) == 0);
    int fds[2];
    CHECK(pipe(fds) == 0);
    int system_size = fcntl(fds[0], F_GETPIPE_SZ);
    CHECK(system_size > 0);
    CHECK(capacity == (size_t)system_size);
    close(fds[0]);
    close(fds[1]);
    CHECK(capacity >= 4096);
}

static void test_write_closed(void)
{
    struct sigaction before;
    sigaction(SIGPIPE, nullptr, &before);
    CHECK(pp_write_closed() == EPIPE);
    struct sigaction after;
    sigaction(SIGPIPE, nullptr, &after);
    CHECK(before.sa_handler == after.sa_handler);

    pid_t pid = fork();
    if (pid == 0) {
        int fds[2];
        if (pipe(fds) == -1) {
            _exit(2);
        }
        close(fds[0]);
        (void)!write(fds[1], "x", 1);
        _exit(0);
    }
    int status;
    CHECK(waitpid(pid, &status, 0) == pid);
    CHECK(WIFSIGNALED(status) && WTERMSIG(status) == SIGPIPE);
}

int main(void)
{
    alarm(60);
    test_read_all();
    test_capture();
    test_capture_large_output();
    test_capture_leaks_nothing();
    test_pipeline();
    test_pipeline_leaks_nothing();
    test_pingpong();
    test_capacity();
    test_write_closed();
    printf("%d passed, %d failed\n", passed, failed);
    return failed == 0 ? 0 : 1;
}
