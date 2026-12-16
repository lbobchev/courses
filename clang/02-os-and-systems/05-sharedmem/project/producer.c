#define _POSIX_C_SOURCE 200809L

#include "shmring.h"

#include <errno.h>
#include <stdio.h>
#include <string.h>
#include <time.h>

static void sleep_ms(long ms)
{
    struct timespec ts = {.tv_sec = ms / 1000, .tv_nsec = (ms % 1000) * 1'000'000L};
    nanosleep(&ts, nullptr);
}

int main(int argc, char *argv[])
{
    const char *name = argc > 1 ? argv[1] : "/clang-course-ring";
    void *addr;
    if (region_create(name, sizeof(ring), &addr) == -1) {
        fprintf(stderr, "%s: create %s: %s\n", argv[0], name, strerror(errno));
        return 1;
    }
    ring *r = addr;
    ring_init(r);
    fprintf(stderr, "producer: ready on %s\n", name);

    char line[RING_MSG_MAX + 2];
    int status = 0;
    while (fgets(line, sizeof line, stdin) != nullptr) {
        size_t length = strcspn(line, "\n");
        if (ring_push_wait(r, line, length) == -1) {
            fprintf(stderr, "%s: push: %s\n", argv[0], strerror(errno));
            status = 1;
            break;
        }
    }
    ring_close(r);
    while (!ring_is_empty(r)) {
        sleep_ms(5);
    }
    sleep_ms(20);
    if (region_destroy(name, r, sizeof *r) == -1) {
        fprintf(stderr, "%s: destroy: %s\n", argv[0], strerror(errno));
        status = 1;
    }
    return status;
}
