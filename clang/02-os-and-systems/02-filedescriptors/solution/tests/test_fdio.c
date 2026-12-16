#define _GNU_SOURCE

#include "../fdio.h"

#include <dirent.h>
#include <errno.h>
#include <fcntl.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/time.h>
#include <sys/wait.h>
#include <time.h>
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

static const char *TMP_A = "test_fdio_a.tmp";
static const char *TMP_B = "test_fdio_b.tmp";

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

static size_t read_file(const char *path, char *buf, size_t size)
{
    int fd = open(path, O_RDONLY);
    if (fd == -1) {
        return 0;
    }
    size_t total = 0;
    ssize_t n;
    while (total < size && (n = read(fd, buf + total, size - total)) > 0) {
        total += (size_t)n;
    }
    close(fd);
    return total;
}

static void sleep_ms(long ms)
{
    struct timespec ts = {.tv_sec = ms / 1000, .tv_nsec = (ms % 1000) * 1000000L};
    nanosleep(&ts, nullptr);
}

static void test_read_and_write_basic(void)
{
    int fds[2];
    CHECK(pipe(fds) == 0);
    CHECK(fd_write_all(fds[1], "hello", 5) == 5);
    char buf[16] = {};
    CHECK(fd_read_retry(fds[0], buf, sizeof buf) == 5);
    CHECK(memcmp(buf, "hello", 5) == 0);
    close(fds[1]);
    CHECK(fd_read_retry(fds[0], buf, sizeof buf) == 0);
    close(fds[0]);
    CHECK(fd_read_retry(fds[0], buf, sizeof buf) == -1);
    CHECK(errno == EBADF);
    CHECK(fd_write_all(-1, "x", 1) == -1 && errno == EBADF);
    CHECK(fd_write_all(1, "", 0) == 0);
}

static void on_alarm(int sig)
{
    (void)sig;
}

static void test_read_retries_after_signal(void)
{
    struct sigaction sa = {.sa_handler = on_alarm};
    sigemptyset(&sa.sa_mask);
    struct sigaction old;
    CHECK(sigaction(SIGALRM, &sa, &old) == 0);

    int fds[2];
    CHECK(pipe(fds) == 0);
    pid_t pid = fork();
    if (pid == 0) {
        close(fds[0]);
        sleep_ms(120);
        if (write(fds[1], "x", 1) != 1) {
            _exit(1);
        }
        _exit(0);
    }
    close(fds[1]);

    struct itimerval timer = {.it_value = {.tv_usec = 20000}};
    setitimer(ITIMER_REAL, &timer, nullptr);
    char c = 0;
    ssize_t n = fd_read_retry(fds[0], &c, 1);
    CHECK(n == 1 && c == 'x');
    close(fds[0]);
    int status;
    waitpid(pid, &status, 0);
    CHECK(WIFEXITED(status) && WEXITSTATUS(status) == 0);
    sigaction(SIGALRM, &old, nullptr);
}

static void test_write_all_handles_partial_writes(void)
{
    enum { SIZE = 300000 };
    char *data = malloc(SIZE);
    if (data == nullptr) {
        CHECK(false);
        return;
    }
    for (int i = 0; i < SIZE; i++) {
        data[i] = (char)('a' + i % 23);
    }
    int fds[2];
    CHECK(pipe(fds) == 0);
    fcntl(fds[1], F_SETPIPE_SZ, 4096);
    pid_t pid = fork();
    if (pid == 0) {
        close(fds[1]);
        sleep_ms(50);
        char *received = malloc(SIZE);
        size_t total = 0;
        ssize_t n;
        while (received != nullptr && total < SIZE && (n = read(fds[0], received + total, SIZE - total < 1000 ? SIZE - total : 1000)) > 0) {
            total += (size_t)n;
        }
        int ok = received != nullptr && total == SIZE && memcmp(received, data, SIZE) == 0;
        free(received);
        free(data);
        _exit(ok ? 0 : 1);
    }
    close(fds[0]);
    CHECK(fd_write_all(fds[1], data, SIZE) == SIZE);
    close(fds[1]);
    int status;
    waitpid(pid, &status, 0);
    CHECK(WIFEXITED(status) && WEXITSTATUS(status) == 0);
    free(data);
}

static void test_write_to_closed_pipe(void)
{
    struct sigaction ignore = {.sa_handler = SIG_IGN};
    sigemptyset(&ignore.sa_mask);
    struct sigaction old;
    sigaction(SIGPIPE, &ignore, &old);
    int fds[2];
    CHECK(pipe(fds) == 0);
    close(fds[0]);
    CHECK(fd_write_all(fds[1], "x", 1) == -1);
    CHECK(errno == EPIPE);
    close(fds[1]);
    sigaction(SIGPIPE, &old, nullptr);
}

static void test_tee_copy(void)
{
    int fds[2];
    CHECK(pipe(fds) == 0);
    const char text[] = "first line\nsecond line\n";
    CHECK(write(fds[1], text, sizeof text - 1) == (ssize_t)sizeof text - 1);
    close(fds[1]);

    int a = open(TMP_A, O_WRONLY | O_CREAT | O_TRUNC, 0644);
    int b = open(TMP_B, O_WRONLY | O_CREAT | O_TRUNC, 0644);
    CHECK(a >= 0 && b >= 0);
    int outs[] = {a, b};
    CHECK(tee_copy(fds[0], outs, 2) == 0);
    close(a);
    close(b);
    close(fds[0]);

    char buf[128] = {};
    CHECK(read_file(TMP_A, buf, sizeof buf) == sizeof text - 1 && memcmp(buf, text, sizeof text - 1) == 0);
    memset(buf, 0, sizeof buf);
    CHECK(read_file(TMP_B, buf, sizeof buf) == sizeof text - 1 && memcmp(buf, text, sizeof text - 1) == 0);
    remove(TMP_A);
    remove(TMP_B);
}

static void test_tee_copy_large_and_errors(void)
{
    enum { SIZE = 200000 };
    int in = open(TMP_A, O_RDWR | O_CREAT | O_TRUNC, 0644);
    char block[1000];
    memset(block, 'z', sizeof block);
    for (int i = 0; i < SIZE / 1000; i++) {
        CHECK(write(in, block, sizeof block) == (ssize_t)sizeof block);
    }
    lseek(in, 0, SEEK_SET);
    int out = open(TMP_B, O_WRONLY | O_CREAT | O_TRUNC, 0644);
    int outs[] = {out};
    CHECK(tee_copy(in, outs, 1) == 0);
    close(out);
    CHECK(lseek(in, 0, SEEK_CUR) == SIZE);
    close(in);
    int check = open(TMP_B, O_RDONLY);
    CHECK(lseek(check, 0, SEEK_END) == SIZE);
    close(check);

    CHECK(tee_copy(-1, outs, 1) == -1);
    int fds[2];
    CHECK(pipe(fds) == 0);
    close(fds[1]);
    int bad[] = {-1};
    CHECK(tee_copy(fds[0], bad, 1) == 0);
    close(fds[0]);
    CHECK(pipe(fds) == 0);
    CHECK(write(fds[1], "x", 1) == 1);
    close(fds[1]);
    CHECK(tee_copy(fds[0], bad, 1) == -1);
    close(fds[0]);
    remove(TMP_A);
    remove(TMP_B);
}

static void test_redirect_and_restore(void)
{
    int before = count_open_fds();
    int saved = -1;
    CHECK(redirect_fd(STDOUT_FILENO, TMP_A, O_WRONLY | O_CREAT | O_TRUNC, &saved) == 0);
    CHECK(saved >= 3);
    CHECK(write(STDOUT_FILENO, "captured\n", 9) == 9);
    CHECK(restore_fd(STDOUT_FILENO, saved) == 0);
    CHECK(count_open_fds() == before);

    char buf[32] = {};
    CHECK(read_file(TMP_A, buf, sizeof buf) == 9 && memcmp(buf, "captured\n", 9) == 0);

    CHECK(redirect_fd(STDOUT_FILENO, TMP_A, O_WRONLY | O_CREAT | O_APPEND, &saved) == 0);
    CHECK(write(STDOUT_FILENO, "more\n", 5) == 5);
    CHECK(restore_fd(STDOUT_FILENO, saved) == 0);
    memset(buf, 0, sizeof buf);
    CHECK(read_file(TMP_A, buf, sizeof buf) == 14);
    CHECK(strcmp(buf, "captured\nmore\n") == 0);
    remove(TMP_A);
}

static void test_redirect_failure_changes_nothing(void)
{
    int before = count_open_fds();
    int saved = -7;
    errno = 0;
    CHECK(redirect_fd(STDOUT_FILENO, "no/such/dir/file.txt", O_WRONLY | O_CREAT, &saved) == -1);
    CHECK(errno == ENOENT);
    CHECK(saved == -7);
    CHECK(count_open_fds() == before);

    errno = 0;
    CHECK(redirect_fd(99, TMP_A, O_WRONLY | O_CREAT | O_TRUNC, &saved) == -1);
    CHECK(errno == EBADF);
    CHECK(count_open_fds() == before);
    remove(TMP_A);
}

static void test_dup_lowest_number(void)
{
    int fd = open("/dev/null", O_RDONLY);
    int copy = dup(fd);
    CHECK(copy == fd + 1);
    close(fd);
    int again = dup(copy);
    CHECK(again == fd);
    close(again);
    close(copy);
}

int main(void)
{
    test_read_and_write_basic();
    test_read_retries_after_signal();
    test_write_all_handles_partial_writes();
    test_write_to_closed_pipe();
    test_tee_copy();
    test_tee_copy_large_and_errors();
    test_redirect_and_restore();
    test_redirect_failure_changes_nothing();
    test_dup_lowest_number();
    printf("%d passed, %d failed\n", passed, failed);
    return failed == 0 ? 0 : 1;
}
