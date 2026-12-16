#define _POSIX_C_SOURCE 200809L
#include "pool.h"

#include <pthread.h>
#include <stdlib.h>

struct bq {
    void **items;
    size_t cap;
    size_t head;
    size_t count;
    bool closed;
    pthread_mutex_t lock;
    pthread_cond_t not_empty;
    pthread_cond_t not_full;
};

bq *bq_new(size_t capacity)
{
    /* TODO(7): ring buffer of capacity items, a mutex, and two condition variables.
       Zero capacity gives nullptr. */
    (void)capacity;
    return nullptr;
}

void bq_free(bq *q)
{
    /* TODO(7): destroy the mutex and the condition variables, free memory. Accept nullptr. */
    (void)q;
}

bool bq_push(bq *q, void *item)
{
    /* TODO(7): wait while the queue is full and open. False when closed. Signal not_empty. */
    (void)q;
    (void)item;
    return false;
}

bool bq_pop(bq *q, void **out)
{
    /* TODO(7): wait while the queue is empty and open. False when closed and empty.
       Items that were pushed before the close are still returned. Signal not_full. */
    (void)q;
    (void)out;
    return false;
}

void bq_close(bq *q)
{
    /* TODO(7): set closed and wake every waiting thread. */
    (void)q;
}

typedef struct {
    pool_fn fn;
    void *arg;
} task;

struct pool {
    bq *queue;
    pthread_t *threads;
    unsigned nthreads;
    size_t pending;
    pthread_mutex_t lock;
    pthread_cond_t idle;
};

[[maybe_unused]] static void *worker(void *arg)
{
    /* TODO(8): pop tasks from p->queue until bq_pop is false. Run each task, free it, then
       decrement pending under the lock and signal idle when it reaches 0. */
    (void)arg;
    return nullptr;
}

pool *pool_new(unsigned workers, size_t queue_capacity)
{
    /* TODO(8): zero workers gives nullptr. Create the queue and start the worker threads. */
    (void)workers;
    (void)queue_capacity;
    return nullptr;
}

bool pool_submit(pool *p, pool_fn fn, void *arg)
{
    /* TODO(8): allocate a task, count it as pending, push it. Undo the count when push fails. */
    (void)p;
    (void)fn;
    (void)arg;
    return false;
}

void pool_wait(pool *p)
{
    /* TODO(8): block until pending is 0. */
    (void)p;
}

void pool_free(pool *p)
{
    /* TODO(8): close the queue, join all workers, free everything. Accept nullptr. */
    (void)p;
}
