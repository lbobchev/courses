#define _POSIX_C_SOURCE 200809L

#include "procs.h"

#include <errno.h>
#include <fcntl.h>
#include <signal.h>
#include <spawn.h>
#include <stdio.h>
#include <string.h>
#include <sys/wait.h>
#include <unistd.h>

extern char **environ;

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

void proc_decode(int wait_status, proc_status *out)
{
    *out = (proc_status){};
    if (WIFEXITED(wait_status)) {
        out->exited = true;
        out->exit_code = WEXITSTATUS(wait_status);
    } else if (WIFSIGNALED(wait_status)) {
        out->signaled = true;
        out->term_signal = WTERMSIG(wait_status);
    }
}

int proc_run_fork(char *const argv[], proc_status *out)
{
    int report[2];
    if (pipe(report) == -1) {
        return -1;
    }
    fcntl(report[0], F_SETFD, FD_CLOEXEC);
    fcntl(report[1], F_SETFD, FD_CLOEXEC);

    pid_t pid = fork();
    if (pid == -1) {
        int saved = errno;
        close(report[0]);
        close(report[1]);
        errno = saved;
        return -1;
    }
    if (pid == 0) {
        close(report[0]);
        execvp(argv[0], argv);
        int exec_errno = errno;
        ssize_t written = write(report[1], &exec_errno, sizeof exec_errno);
        (void)written;
        _exit(127);
    }

    close(report[1]);
    int child_errno = 0;
    ssize_t got;
    do {
        got = read(report[0], &child_errno, sizeof child_errno);
    } while (got == -1 && errno == EINTR);
    close(report[0]);

    int wait_status;
    if (wait_for(pid, &wait_status) == -1) {
        return -1;
    }
    if (got == (ssize_t)sizeof child_errno) {
        errno = child_errno;
        return -1;
    }
    proc_decode(wait_status, out);
    return 0;
}

int proc_run_spawn(char *const argv[], proc_status *out)
{
    pid_t pid;
    int rc = posix_spawnp(&pid, argv[0], nullptr, nullptr, argv, environ);
    if (rc != 0) {
        errno = rc;
        return -1;
    }
    int wait_status;
    if (wait_for(pid, &wait_status) == -1) {
        return -1;
    }
    proc_decode(wait_status, out);
    return 0;
}

size_t proc_describe(const proc_status *status, char *buf, size_t size)
{
    int n;
    if (status->exited) {
        n = snprintf(buf, size, "exited with status %d", status->exit_code);
    } else if (status->signaled) {
        const char *name = strsignal(status->term_signal);
        n = snprintf(buf, size, "killed by signal %d (%s)", status->term_signal,
                     name != nullptr ? name : "unknown");
    } else {
        n = snprintf(buf, size, "unknown state");
    }
    return n < 0 ? 0 : (size_t)n;
}
