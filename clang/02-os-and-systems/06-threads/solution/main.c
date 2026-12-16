#define _POSIX_C_SOURCE 200809L

#include "thpool.h"

#include <errno.h>
#include <pthread.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

typedef struct {
    pthread_mutex_t lock;
    unsigned long long total;
} sum;

typedef struct {
    sum *total;
    unsigned long long value;
} square_job;

static void add_square(void *arg)
{
    square_job *job = arg;
    pthread_mutex_lock(&job->total->lock);
    job->total->total += job->value * job->value;
    pthread_mutex_unlock(&job->total->lock);
}

int main(int argc, char *argv[])
{
    size_t threads = argc > 1 ? strtoul(argv[1], nullptr, 10) : 4;
    size_t tasks = argc > 2 ? strtoul(argv[2], nullptr, 10) : 1000;
    if (threads == 0) {
        fprintf(stderr, "Usage: %s [threads] [tasks]\n", argv[0]);
        return 2;
    }

    thpool *pool = thpool_create(threads, 64);
    if (pool == nullptr) {
        fprintf(stderr, "%s: create pool: %s\n", argv[0], strerror(errno));
        return 1;
    }

    sum total = {.lock = PTHREAD_MUTEX_INITIALIZER};
    square_job *jobs = calloc(tasks ? tasks : 1, sizeof *jobs);
    if (jobs == nullptr) {
        thpool_destroy(pool);
        return 1;
    }
    for (size_t i = 0; i < tasks; i++) {
        jobs[i] = (square_job){.total = &total, .value = i};
        if (thpool_submit_wait(pool, add_square, &jobs[i]) == -1) {
            fprintf(stderr, "%s: submit: %s\n", argv[0], strerror(errno));
            break;
        }
    }
    thpool_wait(pool);
    printf("Sum of squares below %zu = %llu (%zu tasks done by %zu threads)\n", tasks, total.total,
           thpool_completed(pool), threads);
    thpool_destroy(pool);
    free(jobs);
    return 0;
}
