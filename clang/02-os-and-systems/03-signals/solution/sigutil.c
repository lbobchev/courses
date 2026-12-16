#define _POSIX_C_SOURCE 200809L

#include "sigutil.h"

#include <errno.h>
#include <string.h>
#include <sys/wait.h>
#include <unistd.h>

static volatile sig_atomic_t received;
static volatile sig_atomic_t last_signal;
static volatile sig_atomic_t reaped;

int sig_install(int signo, sig_handler_fn handler, int flags)
{
    struct sigaction action = {.sa_handler = handler, .sa_flags = flags};
    sigemptyset(&action.sa_mask);
    return sigaction(signo, &action, nullptr);
}

void sig_count_handler(int signo)
{
    received = received + 1;
    last_signal = signo;
}

int sig_count(void)
{
    return received;
}

int sig_last(void)
{
    return last_signal;
}

void sig_count_reset(void)
{
    received = 0;
    last_signal = 0;
}

void sig_reap_handler(int signo)
{
    (void)signo;
    int saved_errno = errno;
    while (waitpid(-1, nullptr, WNOHANG) > 0) {
        reaped = reaped + 1;
    }
    errno = saved_errno;
}

int sig_reaped(void)
{
    return reaped;
}

void sig_reaped_reset(void)
{
    reaped = 0;
}

int sig_block(int signo, sigset_t *old)
{
    sigset_t set;
    sigemptyset(&set);
    sigaddset(&set, signo);
    return sigprocmask(SIG_BLOCK, &set, old);
}

int sig_restore(const sigset_t *old)
{
    return sigprocmask(SIG_SETMASK, old, nullptr);
}

int sig_wait_count(int signo, int count)
{
    sigset_t old;
    if (sig_block(signo, &old) == -1) {
        return -1;
    }
    sigset_t wait_mask = old;
    sigdelset(&wait_mask, signo);
    while (received < count) {
        sigsuspend(&wait_mask);
    }
    return sig_restore(&old);
}

int sig_write_str(int fd, const char *text)
{
    int saved_errno = errno;
    size_t left = strlen(text);
    while (left > 0) {
        ssize_t n = write(fd, text, left);
        if (n == -1) {
            if (errno == EINTR) {
                continue;
            }
            return -1;
        }
        text += n;
        left -= (size_t)n;
    }
    errno = saved_errno;
    return 0;
}
