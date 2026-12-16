#define _POSIX_C_SOURCE 200809L

#include "pipeutil.h"

#include <stdio.h>
#include <string.h>
#include <sys/wait.h>

constexpr size_t OUTPUT_SIZE = 1 << 16;

static int report(const char *program, int wait_status)
{
    if (WIFEXITED(wait_status)) {
        return WEXITSTATUS(wait_status);
    }
    fprintf(stderr, "%s: child killed by signal %d\n", program, WTERMSIG(wait_status));
    return 128 + WTERMSIG(wait_status);
}

static int usage(const char *program)
{
    fprintf(stderr,
            "Usage: %s ping [message]\n"
            "       %s run command [args...]\n"
            "       %s pipe command [args...] '|' command [args...]\n",
            program, program, program);
    return 2;
}

int main(int argc, char *argv[])
{
    static char output[OUTPUT_SIZE];
    size_t len = 0;
    if (argc < 2) {
        return usage(argv[0]);
    }

    if (strcmp(argv[1], "ping") == 0) {
        ssize_t n = pp_pingpong(argc > 2 ? argv[2] : "ping", output, sizeof output);
        if (n == -1) {
            perror("pingpong");
            return 1;
        }
        printf("Parent received: %s\n", output);
        return 0;
    }

    if (strcmp(argv[1], "run") == 0 && argc > 2) {
        int status;
        if (pp_capture(&argv[2], output, sizeof output, &len, &status) == -1) {
            perror("capture");
            return 1;
        }
        fwrite(output, 1, strlen(output), stdout);
        return report(argv[0], status);
    }

    if (strcmp(argv[1], "pipe") == 0 && argc > 4) {
        int bar = 0;
        for (int i = 2; i < argc; i++) {
            if (strcmp(argv[i], "|") == 0) {
                bar = i;
                break;
            }
        }
        if (bar < 3 || bar == argc - 1) {
            return usage(argv[0]);
        }
        argv[bar] = nullptr;
        int left_status;
        int right_status;
        if (pp_pipeline(&argv[2], &argv[bar + 1], output, sizeof output, &len, &left_status,
                        &right_status) == -1) {
            perror("pipeline");
            return 1;
        }
        fwrite(output, 1, strlen(output), stdout);
        return report(argv[0], right_status);
    }

    return usage(argv[0]);
}
