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
    return prctl(PR_SET_NO_NEW_PRIVS, 1L, 0L, 0L, 0L);
}

static int write_file(const char *path, const char *text)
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
    uid_t uid = geteuid();
    gid_t gid = getegid();
    char map[64];

    if (unshare(CLONE_NEWUSER) < 0)
        return -1;
    if (write_file("/proc/self/setgroups", "deny") < 0)
        return -1;
    snprintf(map, sizeof map, "0 %u 1\n", (unsigned)uid);
    if (write_file("/proc/self/uid_map", map) < 0)
        return -1;
    snprintf(map, sizeof map, "0 %u 1\n", (unsigned)gid);
    if (write_file("/proc/self/gid_map", map) < 0)
        return -1;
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
    int last = sandbox_last_cap();
    int count = 0;

    for (int cap = 0; cap <= last; cap++) {
        int present = prctl(PR_CAPBSET_READ, (unsigned long)cap, 0L, 0L, 0L);
        if (present < 0)
            return -1;
        if (!present)
            continue;
        if (prctl(PR_CAPBSET_DROP, (unsigned long)cap, 0L, 0L, 0L) < 0)
            return -1;
        count++;
    }
    if (dropped)
        *dropped = count;
    return 0;
}
