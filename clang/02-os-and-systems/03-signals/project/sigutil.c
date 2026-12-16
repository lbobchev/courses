#define _POSIX_C_SOURCE 200809L

#include "sigutil.h"

#include <errno.h>
#include <string.h>
#include <sys/wait.h>
#include <unistd.h>

/* Given: the three counters. Handlers write to them, the rest of the program reads them. */
[[maybe_unused]] static volatile sig_atomic_t received;
[[maybe_unused]] static volatile sig_atomic_t last_signal;
[[maybe_unused]] static volatile sig_atomic_t reaped;

/* TODO(1): Install `handler` for `signo` with sigaction(2).
 * Fill a struct sigaction: sa_handler = handler, sa_flags = flags, sa_mask empty (sigemptyset).
 * Return 0 on success. Return -1 and keep errno when sigaction fails (SIGKILL and SIGSTOP give EINVAL). */
int sig_install(int signo, sig_handler_fn handler, int flags)
{
    (void)signo;
    (void)handler;
    (void)flags;
    return -1;
}

/* TODO(2): Handler. Add 1 to `received` and store signo in `last_signal`.
 * Use only async-signal-safe operations: no printf, no malloc. */
void sig_count_handler(int signo)
{
    (void)signo;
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

/* TODO(3): Handler for SIGCHLD. Reap every child that has ended, and count each one in `reaped`.
 *   - Loop on waitpid(-1, nullptr, WNOHANG) while it returns a value above 0.
 *   - Save errno at the start and restore it at the end (waitpid changes errno and the
 *     interrupted code may be reading errno). */
void sig_reap_handler(int signo)
{
    (void)signo;
}

int sig_reaped(void)
{
    return reaped;
}

void sig_reaped_reset(void)
{
    reaped = 0;
}

/* TODO(4): Block `signo` with sigprocmask(SIG_BLOCK, ...). Store the old mask in *old.
 * Return 0 on success and -1 on error. */
int sig_block(int signo, sigset_t *old)
{
    (void)signo;
    (void)old;
    return -1;
}

/* TODO(4): Set the mask back to *old with sigprocmask(SIG_SETMASK, ...). Return 0 or -1. */
int sig_restore(const sigset_t *old)
{
    (void)old;
    return -1;
}

/* TODO(5): Wait until `received` is at least `count`, without a lost wake-up.
 *   1. sig_block(signo, &old). Return -1 if it fails.
 *   2. Copy `old` to wait_mask and remove signo from it (sigdelset).
 *   3. while (received < count) sigsuspend(&wait_mask);
 *   4. sig_restore(&old) and return its result.
 * The check and the sleep must happen with the signal blocked. Then no signal can arrive between them. */
int sig_wait_count(int signo, int count)
{
    (void)signo;
    (void)count;
    return -1;
}

/* TODO(6): Write the whole string to fd. This function must be safe to call in a signal handler.
 *   - Use write(2) in a loop. A write can be short, so advance the pointer.
 *   - Retry on EINTR. On another error return -1 and leave errno as write set it.
 *   - On success return 0 and leave errno as it was when the function started.
 * Do not use printf, fputs or strerror. strlen is allowed. */
int sig_write_str(int fd, const char *text)
{
    (void)fd;
    (void)text;
    return -1;
}
