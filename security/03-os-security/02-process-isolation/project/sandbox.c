#define _GNU_SOURCE
#include "sandbox.h"

#include <errno.h>
#include <fcntl.h>
#include <sched.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/prctl.h>
#include <unistd.h>

#ifndef PR_SET_NO_NEW_PRIVS
#define PR_SET_NO_NEW_PRIVS 38
#endif

int sandbox_set_no_new_privs(void)
{
    /* TODO(1): call prctl with PR_SET_NO_NEW_PRIVS and the value 1 */
    return 0;
}

[[maybe_unused]] static int write_file(const char *path, const char *text)
{
    int fd = open(path, O_WRONLY | O_CLOEXEC);
    if (fd < 0)
        return -1;
    size_t length = strlen(text);
    ssize_t written = write(fd, text, length);
    int saved = errno;
    close(fd);
    if (written < 0 || (size_t)written != length) {
        errno = written < 0 ? saved : EIO;
        return -1;
    }
    return 0;
}

int sandbox_enter_userns(void)
{
    /* TODO(2): unshare(CLONE_NEWUSER), then write setgroups, uid_map and gid_map so that this user is 0 inside */
    return 0;
}

int sandbox_last_cap(void)
{
    int last = 40;
    FILE *file = fopen("/proc/sys/kernel/cap_last_cap", "re");
    if (file) {
        int value;
        if (fscanf(file, "%d", &value) == 1 && value > 0 && value < 64)
            last = value;
        fclose(file);
    }
    return last;
}

int sandbox_drop_bounding_set(int *dropped)
{
    /* TODO(3): for each capability up to sandbox_last_cap(), read and drop it from the bounding set; count the drops */
    if (dropped)
        *dropped = 0;
    return 0;
}
