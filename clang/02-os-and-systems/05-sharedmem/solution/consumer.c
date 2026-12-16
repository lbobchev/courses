#define _POSIX_C_SOURCE 200809L

#include "shmring.h"

#include <errno.h>
#include <stdio.h>
#include <string.h>
#include <sys/mman.h>
#include <time.h>

static int open_with_retry(const char *name, void **addr)
{
    for (int attempt = 0; attempt < 200; attempt++) {
        if (region_open(name, sizeof(ring), addr) == 0) {
            return 0;
        }
        if (errno != ENOENT) {
            return -1;
        }
        struct timespec ts = {.tv_nsec = 25'000'000L};
        nanosleep(&ts, nullptr);
    }
    return -1;
}

int main(int argc, char *argv[])
{
    const char *name = argc > 1 ? argv[1] : "/clang-course-ring";
    void *addr;
    if (open_with_retry(name, &addr) == -1) {
        fprintf(stderr, "%s: open %s: %s\n", argv[0], name, strerror(errno));
        return 1;
    }
    ring *r = addr;

    char buf[RING_MSG_MAX];
    ssize_t n;
    while ((n = ring_pop_wait(r, buf, sizeof buf)) >= 0) {
        printf("%.*s\n", (int)n, buf);
    }
    int status = errno == EPIPE ? 0 : 1;
    if (status != 0) {
        fprintf(stderr, "%s: pop: %s\n", argv[0], strerror(errno));
    }
    if (munmap(addr, sizeof *r) == -1) {
        status = 1;
    }
    return status;
}
