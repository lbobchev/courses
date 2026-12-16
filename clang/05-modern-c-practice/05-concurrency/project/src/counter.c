#define _POSIX_C_SOURCE 200809L
#include "counter.h"

#include <pthread.h>
#include <stdatomic.h>
#include <stdlib.h>

unsigned long counter_mutex_run(unsigned nthreads, unsigned iters)
{
    /* TODO(3): start nthreads pthreads. Each adds 1 to one shared counter iters times under a
       pthread_mutex_t. Join all threads. Return the counter. */
    (void)nthreads;
    (void)iters;
    return 0;
}

unsigned long counter_atomic_run(unsigned nthreads, unsigned iters)
{
    /* TODO(4): same job with an atomic_ulong and atomic_fetch_add_explicit. No mutex. */
    (void)nthreads;
    (void)iters;
    return 0;
}

[[maybe_unused]] static pthread_once_t config_once = PTHREAD_ONCE_INIT;
[[maybe_unused]] static struct config config_storage;
[[maybe_unused]] static atomic_uint init_count;

const struct config *config_get(void)
{
    /* TODO(5): initialize config_storage exactly once with pthread_once. Set value to 42
       and count each call of the init function in init_count. */
    return nullptr;
}

unsigned config_init_count(void)
{
    /* TODO(5) */
    return 99;
}

unsigned tl_next(void)
{
    /* TODO(6): return 1, 2, 3 ... separately for each thread. Use a thread_local variable. */
    return 0;
}
