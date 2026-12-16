#define _GNU_SOURCE
#include "sandbox.h"

#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

enum { EXIT_USAGE = 125, EXIT_NOEXEC = 127 };

static int usage(void)
{
    fputs("usage: sandbox [--userns] [--drop-caps] [--strict] [--no-new-privs] -- command [args...]\n", stderr);
    return EXIT_USAGE;
}

int main(int argc, char **argv)
{
    bool userns = false;
    bool drop_caps = false;
    bool strict = false;
    bool no_new_privs = false;
    int index = 1;

    for (; index < argc; index++) {
        if (strcmp(argv[index], "--") == 0) {
            index++;
            break;
        }
        if (strcmp(argv[index], "--userns") == 0)
            userns = true;
        else if (strcmp(argv[index], "--drop-caps") == 0)
            drop_caps = true;
        else if (strcmp(argv[index], "--strict") == 0)
            strict = true;
        else if (strcmp(argv[index], "--no-new-privs") == 0)
            no_new_privs = true;
        else
            return usage();
    }
    if (index >= argc)
        return usage();

    if (userns && sandbox_enter_userns() < 0) {
        fprintf(stderr, "sandbox: userns: %s\n", strerror(errno));
        return EXIT_USAGE;
    }
    if (drop_caps) {
        int dropped = 0;
        if (sandbox_drop_bounding_set(&dropped) < 0) {
            int saved = errno;
            if (strict || saved != EPERM) {
                fprintf(stderr, "sandbox: drop-caps: %s\n", strerror(saved));
                return EXIT_USAGE;
            }
            fputs("sandbox: skip: bounding set not changed (EPERM)\n", stderr);
        }
    }
    if (no_new_privs && sandbox_set_no_new_privs() < 0) {
        fprintf(stderr, "sandbox: no-new-privs: %s\n", strerror(errno));
        return EXIT_USAGE;
    }

    execvp(argv[index], &argv[index]);
    fprintf(stderr, "sandbox: exec %s: %s\n", argv[index], strerror(errno));
    return EXIT_NOEXEC;
}
