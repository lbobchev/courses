#ifndef CHECK_H
#define CHECK_H

#define _POSIX_C_SOURCE 200809L
#include <stdio.h>
#include <stdlib.h>
#include <sys/wait.h>
#include <unistd.h>

static int check_total;
static int check_passed;

#define CHECK(cond)                                                          \
    do {                                                                     \
        if (!(cond)) {                                                       \
            fprintf(stderr, "  %s:%d: CHECK(%s) failed\n", __FILE__,         \
                    __LINE__, #cond);                                        \
            _exit(1);                                                        \
        }                                                                    \
    } while (0)

static inline void run_test(const char *name, void (*fn)(void))
{
    fflush(stdout);
    check_total++;
    pid_t pid = fork();
    if (pid == 0) {
        fn();
        exit(0);
    }
    int status = 0;
    waitpid(pid, &status, 0);
    if (WIFEXITED(status) && WEXITSTATUS(status) == 0) {
        check_passed++;
        printf("PASS %s\n", name);
    } else {
        printf("FAIL %s\n", name);
    }
}

#define RUN(fn) run_test(#fn, fn)

static inline int check_summary(void)
{
    printf("%d passed, %d failed\n", check_passed, check_total - check_passed);
    return check_total == check_passed ? 0 : 1;
}

#endif
