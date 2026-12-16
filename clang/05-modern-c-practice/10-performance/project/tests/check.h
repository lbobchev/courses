#ifndef CHECK_H
#define CHECK_H

#define _POSIX_C_SOURCE 200809L
#include <stdio.h>
#include <time.h>

static int check_total;
static int check_failed_tests;
static int check_failures;

#define CHECK(cond)                                                          \
    do {                                                                     \
        if (!(cond)) {                                                       \
            fprintf(stderr, "  %s:%d: CHECK(%s) failed\n", __FILE__,         \
                    __LINE__, #cond);                                        \
            check_failures++;                                                \
        }                                                                    \
    } while (0)

#define RUN(fn)                                                              \
    do {                                                                     \
        int before_ = check_failures;                                        \
        check_total++;                                                       \
        fn();                                                                \
        if (check_failures == before_) {                                     \
            printf("PASS %s\n", #fn);                                        \
        } else {                                                             \
            check_failed_tests++;                                            \
            printf("FAIL %s\n", #fn);                                        \
        }                                                                    \
    } while (0)

static inline int check_summary(void)
{
    printf("%d passed, %d failed\n", check_total - check_failed_tests, check_failed_tests);
    return check_failed_tests == 0 ? 0 : 1;
}

#endif
