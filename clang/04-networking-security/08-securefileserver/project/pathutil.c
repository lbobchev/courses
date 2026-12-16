#include "pathutil.h"

#include <errno.h>
#include <fcntl.h>
#include <linux/openat2.h>
#include <string.h>
#include <sys/syscall.h>
#include <unistd.h>

// TODO(1): decode %XX (upper or lower case hex) into out. Return -1 for a bad escape, an encoded NUL (%00), or output that does not fit.
int url_decode(const char *in, char *out, size_t out_size)
{
    (void)in;
    (void)out;
    (void)out_size;
    return -1;
}

static int sys_openat2(int dirfd, const char *path, const struct open_how *how)
{
    return (int)syscall(SYS_openat2, dirfd, path, how, sizeof *how);
}

bool openat2_available(void)
{
    struct open_how how = {.flags = O_RDONLY | O_CLOEXEC, .resolve = RESOLVE_BENEATH};
    int fd = sys_openat2(AT_FDCWD, ".", &how);
    if (fd < 0)
        return errno != ENOSYS && errno != EPERM;
    close(fd);
    return true;
}

// TODO(3): open rel one component at a time with openat(O_NOFOLLOW), starting from a duplicate of dirfd.
// Reject ".." with errno EXDEV. Use O_DIRECTORY for every component except the last. Close each intermediate fd.
static int open_walk(int dirfd, const char *rel)
{
    (void)dirfd;
    (void)rel;
    errno = ENOSYS;
    return -1;
}

// TODO(2): reject an invalid dirfd, a null, empty, or absolute rel with EINVAL.
// If allow_openat2 is true, call sys_openat2 with O_RDONLY | O_CLOEXEC | O_NOFOLLOW and
// RESOLVE_BENEATH | RESOLVE_NO_MAGICLINKS. Use open_walk when openat2 fails with ENOSYS or is not allowed.
int open_beneath(int dirfd, const char *rel, bool allow_openat2)
{
    (void)dirfd;
    (void)rel;
    (void)allow_openat2;
    (void)sys_openat2;
    return open_walk(dirfd, rel);
}
