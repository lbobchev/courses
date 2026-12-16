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

/* Given: wait for one child. Retries when a signal interrupts waitpid (EINTR). */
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

/* TODO(1): Fill *out from the status that waitpid gave.
 * Start with an all-zero proc_status. Use WIFEXITED and WEXITSTATUS for a normal exit.
 * Use WIFSIGNALED and WTERMSIG for a death by signal. */
void proc_decode(int wait_status, proc_status *out)
{
    (void)wait_status;
    *out = (proc_status){};
}

/* TODO(2): Start argv[0] (searched in PATH) in a child process and wait for it. Steps:
 *   1. Make a pipe `report`. Set FD_CLOEXEC on both ends with fcntl(F_SETFD).
 *   2. fork. On failure close both ends, restore errno, return -1.
 *   3. Child: close report[0]; execvp(argv[0], argv). If execvp returns, write errno (an int) to
 *      report[1] and call _exit(127). Never use exit() in the child.
 *   4. Parent: close report[1]; read an int from report[0] (retry on EINTR); close report[0].
 *   5. wait_for(pid, ...). If the parent read a whole int, the exec failed: set errno to it, return -1.
 *   6. Otherwise decode the status with proc_decode and return 0.
 * The pipe closes by itself when exec works (FD_CLOEXEC), so the parent reads 0 bytes. */
int proc_run_fork(char *const argv[], proc_status *out)
{
    (void)argv;
    (void)out;
    errno = ENOSYS;
    return -1;
}

/* TODO(3): The same result with posix_spawnp(&pid, argv[0], nullptr, nullptr, argv, environ).
 * posix_spawnp returns an error number (not -1): when it is not 0, set errno to it and return -1.
 * Then wait_for the pid and decode the status. */
int proc_run_spawn(char *const argv[], proc_status *out)
{
    (void)argv;
    (void)out;
    errno = ENOSYS;
    return -1;
}

/* TODO(4): Write one line into buf with snprintf and return its length (0 on an snprintf error):
 *   exited:   "exited with status 3"
 *   signaled: "killed by signal 9 (Killed)"   (the name comes from strsignal)
 *   other:    "unknown state" */
size_t proc_describe(const proc_status *status, char *buf, size_t size)
{
    (void)status;
    (void)buf;
    (void)size;
    return 0;
}
