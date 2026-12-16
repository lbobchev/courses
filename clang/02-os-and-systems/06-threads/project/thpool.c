#define _POSIX_C_SOURCE 200809L

#include "thpool.h"

#include <errno.h>
#include <pthread.h>
#include <stdbool.h>
#include <stdlib.h>

typedef struct {
    thpool_func func;
    void *arg;
} task;

struct thpool {
    pthread_t *threads;
    size_t thread_count;

    task *queue;
    size_t capacity;
    size_t head;
    size_t count;
    size_t active;
    size_t completed;
    bool stopping;

    pthread_mutex_t lock;
    pthread_cond_t not_empty;
    pthread_cond_t not_full;
    pthread_cond_t idle;
};

/* TODO(1): The worker loop. Every thread runs this function.
 *   - Lock the pool. Loop:
 *   - While the queue is empty and the pool is not stopping, pthread_cond_wait on not_empty.
 *     Always re-check the condition in a while loop (spurious wake-ups happen).
 *   - If the queue is empty here, the pool is stopping and all work is done: unlock and return nullptr.
 *   - Take the task at queue[head], advance head (wrap around at capacity), count--, active++.
 *   - Signal not_full (a slot is free). Unlock. Run the task WITHOUT the lock.
 *   - Lock again. active--, completed++. If count == 0 and active == 0, broadcast idle.
 * Stop only when the queue is empty, so a destroy never drops queued work. */
[[maybe_unused]] static void *worker(void *arg)
{
    (void)arg;
    return nullptr;
}

/* TODO(5): Tell the workers to stop, then wait for them.
 *   - Lock. Set stopping = true. Broadcast not_empty and not_full (wake every sleeping thread). Unlock.
 *   - pthread_join the first pool->thread_count threads. */
static void stop_and_join(thpool *pool)
{
    (void)pool;
}

/* Given: destroy the locks and free the memory. Call it only when no worker runs. */
[[maybe_unused]] static void release(thpool *pool)
{
    pthread_cond_destroy(&pool->idle);
    pthread_cond_destroy(&pool->not_full);
    pthread_cond_destroy(&pool->not_empty);
    pthread_mutex_destroy(&pool->lock);
    free(pool->queue);
    free(pool->threads);
    free(pool);
}

/* TODO(2): Make a pool.
 *   - If thread_count or queue_capacity is 0, fail with errno EINVAL and return nullptr.
 *   - calloc the pool, the thread array (thread_count entries) and the queue (queue_capacity entries).
 *     Free everything that was allocated if one allocation fails.
 *   - Set capacity. Initialize the mutex and the three condition variables
 *     (pthread_mutex_init, pthread_cond_init with nullptr attributes).
 *   - Start thread_count workers with pthread_create(&pool->threads[i], nullptr, worker, pool).
 *     Increase pool->thread_count after each success. pthread_create returns the error number.
 *   - If a thread cannot start: stop_and_join(pool), release(pool), set errno to the error, return nullptr. */
thpool *thpool_create(size_t thread_count, size_t queue_capacity)
{
    (void)thread_count;
    (void)queue_capacity;
    errno = ENOSYS;
    return nullptr;
}

/* TODO(3): Add a task to the queue.
 *   - func == nullptr: fail with EINVAL.
 *   - Lock. If block is true, wait on not_full while the queue is full and the pool is not stopping.
 *   - If the pool is stopping, unlock and fail with ECANCELED.
 *   - If the queue is full (block is false), unlock and fail with EAGAIN.
 *   - Store the task at index (head + count) % capacity, count++, signal not_empty, unlock, return 0.
 * Never drop a task without an error. */
[[maybe_unused]] static int submit(thpool *pool, thpool_func func, void *arg, bool block)
{
    (void)pool;
    (void)func;
    (void)arg;
    (void)block;
    errno = ENOSYS;
    return -1;
}

int thpool_submit(thpool *pool, thpool_func func, void *arg)
{
    return submit(pool, func, arg, false);
}

int thpool_submit_wait(thpool *pool, thpool_func func, void *arg)
{
    return submit(pool, func, arg, true);
}

/* TODO(4): Block until the queue is empty and no task runs (count == 0 and active == 0).
 * Lock, wait on idle in a while loop, unlock. */
void thpool_wait(thpool *pool)
{
    (void)pool;
}

size_t thpool_completed(thpool *pool)
{
    pthread_mutex_lock(&pool->lock);
    size_t done = pool->completed;
    pthread_mutex_unlock(&pool->lock);
    return done;
}

/* Given: wait for the workers, free the pool. Queued tasks still run (see the worker). */
void thpool_destroy(thpool *pool)
{
    if (pool == nullptr) {
        return;
    }
    stop_and_join(pool);
    release(pool);
}
