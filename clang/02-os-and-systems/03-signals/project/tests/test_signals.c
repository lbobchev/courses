#define _POSIX_C_SOURCE 200809L

#include "../sigutil.h"

#include <errno.h>
#include <signal.h>
#include <stdio.h>
#include <string.h>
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

static void sleep_ms(long ms)
{
    struct timespec ts = {.tv_sec = ms / 1000, .tv_nsec = (ms % 1000) * 1'000'000L};
    nanosleep(&ts, nullptr);
}

static volatile sig_atomic_t timed_out;

static void on_alarm(int signo)
{
    (void)signo;
    timed_out = 1;
}

static void set_disposition(int signo, sig_handler_fn handler)
{
    struct sigaction action = {.sa_handler = handler};
    sigemptyset(&action.sa_mask);
    sigaction(signo, &action, nullptr);
}

static void test_install(void)
{
    CHECK(sig_install(SIGUSR1, sig_count_handler, SA_RESTART) == 0);
    struct sigaction query;
    CHECK(sigaction(SIGUSR1, nullptr, &query) == 0);
    CHECK(query.sa_handler == sig_count_handler);
    CHECK((query.sa_flags & SA_RESTART) != 0);
    CHECK(sigismember(&query.sa_mask, SIGUSR1) == 0);

    CHECK(sig_install(SIGUSR2, sig_count_handler, 0) == 0);
    CHECK(sigaction(SIGUSR2, nullptr, &query) == 0);
    CHECK((query.sa_flags & SA_RESTART) == 0);

    errno = 0;
    CHECK(sig_install(SIGKILL, sig_count_handler, 0) == -1);
    CHECK(errno == EINVAL);
    errno = 0;
    CHECK(sig_install(SIGSTOP, sig_count_handler, 0) == -1);
    CHECK(errno == EINVAL);
    set_disposition(SIGUSR2, SIG_IGN);
}

static void test_count_handler(void)
{
    sig_count_reset();
    CHECK(sig_count() == 0 && sig_last() == 0);
    CHECK(raise(SIGUSR1) == 0);
    CHECK(sig_count() == 1);
    CHECK(sig_last() == SIGUSR1);
    CHECK(raise(SIGUSR1) == 0);
    CHECK(raise(SIGUSR1) == 0);
    CHECK(sig_count() == 3);
    sig_count_reset();
    CHECK(sig_count() == 0);
}

static void test_block_and_restore(void)
{
    sig_count_reset();
    sigset_t old;
    CHECK(sig_block(SIGUSR1, &old) == 0);
    CHECK(sigismember(&old, SIGUSR1) == 0);

    sigset_t now;
    sigprocmask(SIG_SETMASK, nullptr, &now);
    CHECK(sigismember(&now, SIGUSR1) == 1);

    CHECK(raise(SIGUSR1) == 0);
    CHECK(sig_count() == 0);
    sigset_t pending;
    sigpending(&pending);
    CHECK(sigismember(&pending, SIGUSR1) == 1);

    CHECK(sig_restore(&old) == 0);
    CHECK(sig_count() == 1);
    sigprocmask(SIG_SETMASK, nullptr, &now);
    CHECK(sigismember(&now, SIGUSR1) == 0);
}

static void test_block_coalesces_standard_signals(void)
{
    sig_count_reset();
    sigset_t old;
    CHECK(sig_block(SIGUSR1, &old) == 0);
    for (int i = 0; i < 5; i++) {
        CHECK(raise(SIGUSR1) == 0);
    }
    CHECK(sig_restore(&old) == 0);
    CHECK(sig_count() == 1);
}

static void test_wait_count(void)
{
    sig_count_reset();
    pid_t parent = getpid();
    alarm(10);
    pid_t pid = fork();
    if (pid == 0) {
        for (int i = 0; i < 3; i++) {
            sleep_ms(60);
            kill(parent, SIGUSR1);
        }
        _exit(0);
    }
    CHECK(sig_wait_count(SIGUSR1, 3) == 0);
    CHECK(sig_count() == 3);
    alarm(0);

    sigset_t now;
    sigprocmask(SIG_SETMASK, nullptr, &now);
    CHECK(sigismember(&now, SIGUSR1) == 0);
    int status;
    CHECK(waitpid(pid, &status, 0) == pid);
    CHECK(WIFEXITED(status) && WEXITSTATUS(status) == 0);
}

static void test_wait_count_already_reached(void)
{
    sig_count_reset();
    CHECK(raise(SIGUSR1) == 0);
    CHECK(raise(SIGUSR1) == 0);
    alarm(10);
    CHECK(sig_wait_count(SIGUSR1, 2) == 0);
    alarm(0);
}

static void test_reap_handler(void)
{
    CHECK(sig_install(SIGCHLD, sig_reap_handler, SA_RESTART | SA_NOCLDSTOP) == 0);
    sig_reaped_reset();

    sigset_t old;
    CHECK(sig_block(SIGCHLD, &old) == 0);
    constexpr int CHILDREN = 8;
    for (int i = 0; i < CHILDREN; i++) {
        pid_t pid = fork();
        if (pid == 0) {
            _exit(i);
        }
    }
    sigset_t wait_mask = old;
    sigdelset(&wait_mask, SIGCHLD);
    struct sigaction alarm_action = {.sa_handler = on_alarm};
    sigemptyset(&alarm_action.sa_mask);
    sigaction(SIGALRM, &alarm_action, nullptr);
    timed_out = 0;
    alarm(3);
    while (sig_reaped() < CHILDREN && !timed_out) {
        sigsuspend(&wait_mask);
    }
    alarm(0);
    set_disposition(SIGALRM, SIG_DFL);
    CHECK(!timed_out);
    CHECK(sig_restore(&old) == 0);

    CHECK(sig_reaped() == CHILDREN);
    errno = 0;
    CHECK(waitpid(-1, nullptr, WNOHANG) == -1);
    CHECK(errno == ECHILD);
    set_disposition(SIGCHLD, SIG_DFL);
}

static void test_reap_handler_keeps_errno(void)
{
    CHECK(sig_install(SIGCHLD, sig_reap_handler, SA_RESTART) == 0);
    sig_reaped_reset();
    errno = EBADF;
    CHECK(raise(SIGCHLD) == 0);
    CHECK(errno == EBADF);
    CHECK(sig_reaped() == 0);
    set_disposition(SIGCHLD, SIG_DFL);
}

static void test_write_str(void)
{
    int fds[2];
    CHECK(pipe(fds) == 0);
    errno = EBADF;
    CHECK(sig_write_str(fds[1], "hello") == 0);
    CHECK(errno == EBADF);
    CHECK(sig_write_str(fds[1], "") == 0);
    CHECK(sig_write_str(fds[1], " world\n") == 0);
    close(fds[1]);
    char buf[32] = {};
    ssize_t n = read(fds[0], buf, sizeof buf - 1);
    CHECK(n == 12);
    CHECK(strcmp(buf, "hello world\n") == 0);
    close(fds[0]);

    CHECK(pipe(fds) == 0);
    close(fds[0]);
    struct sigaction ign = {.sa_handler = SIG_IGN};
    sigemptyset(&ign.sa_mask);
    struct sigaction old;
    sigaction(SIGPIPE, &ign, &old);
    errno = 0;
    CHECK(sig_write_str(fds[1], "x") == -1);
    CHECK(errno == EPIPE);
    sigaction(SIGPIPE, &old, nullptr);
    close(fds[1]);
}

static int handler_fd;

static void write_in_handler(int signo)
{
    (void)signo;
    (void)sig_write_str(handler_fd, "caught\n");
}

static void test_write_str_inside_handler(void)
{
    int fds[2];
    CHECK(pipe(fds) == 0);
    handler_fd = fds[1];
    CHECK(sig_install(SIGUSR2, write_in_handler, 0) == 0);
    CHECK(raise(SIGUSR2) == 0);
    close(fds[1]);
    char buf[16] = {};
    CHECK(read(fds[0], buf, sizeof buf - 1) == 7);
    CHECK(strcmp(buf, "caught\n") == 0);
    close(fds[0]);
    set_disposition(SIGUSR2, SIG_IGN);
}

int main(void)
{
    set_disposition(SIGUSR1, SIG_IGN);
    set_disposition(SIGUSR2, SIG_IGN);
    test_install();
    test_count_handler();
    test_block_and_restore();
    test_block_coalesces_standard_signals();
    test_wait_count();
    test_wait_count_already_reached();
    test_reap_handler();
    test_reap_handler_keeps_errno();
    test_write_str();
    test_write_str_inside_handler();
    printf("%d passed, %d failed\n", passed, failed);
    return failed == 0 ? 0 : 1;
}
