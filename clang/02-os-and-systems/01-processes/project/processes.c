#include "procs.h"

#include <errno.h>
#include <stdio.h>
#include <string.h>

int main(int argc, char *argv[])
{
    bool use_spawn = argc > 1 && strcmp(argv[1], "--spawn") == 0;
    int first = use_spawn ? 2 : 1;
    if (argc <= first) {
        fprintf(stderr, "Usage: %s [--spawn] <command> [args...]\n", argv[0]);
        return 2;
    }

    proc_status status;
    char *const *command = &argv[first];
    int rc = use_spawn ? proc_run_spawn(command, &status) : proc_run_fork(command, &status);
    if (rc == -1) {
        fprintf(stderr, "%s: %s: %s\n", argv[0], command[0], strerror(errno));
        return 127;
    }

    char text[96];
    (void)proc_describe(&status, text, sizeof text);
    printf("Child %s\n", text);
    return 0;
}
