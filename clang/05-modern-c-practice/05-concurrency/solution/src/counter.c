#define _POSIX_C_SOURCE 200809L
#include "counter.h"

#include <pthread.h>
#include <stdatomic.h>
#include <stdlib.h>

typedef struct {
    unsigned iters;
    unsigned long *total;
    pthread_mutex_t *lock;
    atomic_ulong *atomic_total;
} job;

static void *run_locked(void *arg)
{
    job *j = arg;
    for (unsigned i = 0; i < j->iters; i++) {
        pthread_mutex_lock(j->lock);
        (*j->total)++;
        pthread_mutex_unlock(j->lock);
    }
    return nullptr;
}

static void *run_atomic(void *arg)
{
    job *j = arg;
    for (unsigned i = 0; i < j->iters; i++) {
        atomic_fetch_add_explicit(j->atomic_total, 1, memory_order_relaxed);
    }
    return nullptr;
}

static unsigned long run_threads(unsigned nthreads, void *(*fn)(void *), job *j)
{
    pthread_t *t = calloc(nthreads, sizeof *t);
    if (t == nullptr) {
        return 0;
    }
    unsigned started = 0;
    for (; started < nthreads; started++) {
        if (pthread_create(&t[started], nullptr, fn, j) != 0) {
            break;
        }
    }
    for (unsigned i = 0; i < started; i++) {
        pthread_join(t[i], nullptr);
    }
    free(t);
    return started;
}

unsigned long counter_mutex_run(unsigned nthreads, unsigned iters)
{
    pthread_mutex_t lock = PTHREAD_MUTEX_INITIALIZER;
    unsigned long total = 0;
    job j = {.iters = iters, .total = &total, .lock = &lock};
    run_threads(nthreads, run_locked, &j);
    pthread_mutex_destroy(&lock);
    return total;
}

unsigned long counter_atomic_run(unsigned nthreads, unsigned iters)
{
    atomic_ulong total = 0;
    job j = {.iters = iters, .atomic_total = &total};
    run_threads(nthreads, run_atomic, &j);
    return total;
}

static pthread_once_t config_once = PTHREAD_ONCE_INIT;
static struct config config_storage;
static atomic_uint init_count;

static void config_init(void)
{
    atomic_fetch_add(&init_count, 1);
    config_storage.value = 42;
}

const struct config *config_get(void)
{
    pthread_once(&config_once, config_init);
    return &config_storage;
}

unsigned config_init_count(void)
{
    return atomic_load(&init_count);
}

unsigned tl_next(void)
{
    static thread_local unsigned n;
    return ++n;
}
