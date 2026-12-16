#define _POSIX_C_SOURCE 200809L

#include "fdio.h"

#include <errno.h>
#include <fcntl.h>
#include <signal.h>
#include <stdio.h>
#include <string.h>
#include <unistd.h>

constexpr int MAX_OUTPUTS = 64;

int main(int argc, char *argv[])
{
    int flags = O_WRONLY | O_CREAT | O_TRUNC;
    int first = 1;
    if (argc > 1 && strcmp(argv[1], "-a") == 0) {
        flags = O_WRONLY | O_CREAT | O_APPEND;
        first = 2;
    }
    if (argc - first > MAX_OUTPUTS - 1) {
        fprintf(stderr, "%s: too many files\n", argv[0]);
        return 2;
    }
    signal(SIGPIPE, SIG_IGN);

    int outputs[MAX_OUTPUTS];
    size_t count = 0;
    outputs[count++] = STDOUT_FILENO;
    int status = 0;
    for (int i = first; i < argc; i++) {
        int fd = open(argv[i], flags | O_CLOEXEC, 0644);
        if (fd == -1) {
            fprintf(stderr, "%s: %s: %s\n", argv[0], argv[i], strerror(errno));
            status = 1;
            continue;
        }
        outputs[count++] = fd;
    }

    if (tee_copy(STDIN_FILENO, outputs, count) == -1) {
        fprintf(stderr, "%s: %s\n", argv[0], strerror(errno));
        status = 1;
    }
    for (size_t i = 1; i < count; i++) {
        if (close(outputs[i]) == -1) {
            fprintf(stderr, "%s: close: %s\n", argv[0], strerror(errno));
            status = 1;
        }
    }
    return status;
}
