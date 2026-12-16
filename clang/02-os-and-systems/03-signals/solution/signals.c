#define _POSIX_C_SOURCE 200809L

#include "sigutil.h"

#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>

constexpr int CHILD_TICKS = 8;
constexpr int PARENT_TICKS = 6;

static void sleep_ms(long ms)
{
    struct timespec ts = {.tv_sec = ms / 1000, .tv_nsec = (ms % 1000) * 1'000'000L};
    nanosleep(&ts, nullptr);
}

static void child_main(long tick_ms)
{
    struct sigaction dfl = {.sa_handler = SIG_DFL};
    sigemptyset(&dfl.sa_mask);
    sigaction(SIGINT, &dfl, nullptr);
    for (int i = 0; i < CHILD_TICKS; i++) {
        sleep_ms(tick_ms);
    }
    _exit(0);
}

int main(int argc, char *argv[])
{
    long tick_ms = argc > 1 ? strtol(argv[1], nullptr, 10) : 500;
    if (tick_ms <= 0) {
        fprintf(stderr, "Usage: %s [tick_ms]\n", argv[0]);
        return 2;
    }
    if (sig_install(SIGINT, sig_count_handler, SA_RESTART) == -1) {
        perror("sigaction SIGINT");
        return 1;
    }
    if (sig_install(SIGCHLD, sig_reap_handler, SA_RESTART | SA_NOCLDSTOP) == -1) {
        perror("sigaction SIGCHLD");
        return 1;
    }

    while (sig_count() == 0) {
        pid_t pid = fork();
        if (pid == -1) {
            perror("fork");
            break;
        }
        if (pid == 0) {
            child_main(tick_ms);
        }
        for (int i = 0; i < PARENT_TICKS && sig_count() == 0; i++) {
            printf(".");
            fflush(stdout);
            sleep_ms(tick_ms);
        }
    }

    printf("\nShutting down...\n");
    fflush(stdout);
    while (wait(nullptr) != -1 || errno == EINTR) {
    }
    return 0;
}
