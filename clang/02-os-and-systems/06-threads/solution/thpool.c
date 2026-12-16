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

static void *worker(void *arg)
{
    thpool *pool = arg;
    pthread_mutex_lock(&pool->lock);
    for (;;) {
        while (pool->count == 0 && !pool->stopping) {
            pthread_cond_wait(&pool->not_empty, &pool->lock);
        }
        if (pool->count == 0) {
            pthread_mutex_unlock(&pool->lock);
            return nullptr;
        }
        task next = pool->queue[pool->head];
        pool->head = (pool->head + 1) % pool->capacity;
        pool->count--;
        pool->active++;
        pthread_cond_signal(&pool->not_full);
        pthread_mutex_unlock(&pool->lock);

        next.func(next.arg);

        pthread_mutex_lock(&pool->lock);
        pool->active--;
        pool->completed++;
        if (pool->count == 0 && pool->active == 0) {
            pthread_cond_broadcast(&pool->idle);
        }
    }
}

static void stop_and_join(thpool *pool)
{
    pthread_mutex_lock(&pool->lock);
    pool->stopping = true;
    pthread_cond_broadcast(&pool->not_empty);
    pthread_cond_broadcast(&pool->not_full);
    pthread_mutex_unlock(&pool->lock);
    for (size_t i = 0; i < pool->thread_count; i++) {
        pthread_join(pool->threads[i], nullptr);
    }
}

static void release(thpool *pool)
{
    pthread_cond_destroy(&pool->idle);
    pthread_cond_destroy(&pool->not_full);
    pthread_cond_destroy(&pool->not_empty);
    pthread_mutex_destroy(&pool->lock);
    free(pool->queue);
    free(pool->threads);
    free(pool);
}

thpool *thpool_create(size_t thread_count, size_t queue_capacity)
{
    if (thread_count == 0 || queue_capacity == 0) {
        errno = EINVAL;
        return nullptr;
    }
    thpool *pool = calloc(1, sizeof *pool);
    if (pool == nullptr) {
        return nullptr;
    }
    pool->threads = calloc(thread_count, sizeof *pool->threads);
    pool->queue = calloc(queue_capacity, sizeof *pool->queue);
    if (pool->threads == nullptr || pool->queue == nullptr) {
        free(pool->threads);
        free(pool->queue);
        free(pool);
        return nullptr;
    }
    pool->capacity = queue_capacity;
    pthread_mutex_init(&pool->lock, nullptr);
    pthread_cond_init(&pool->not_empty, nullptr);
    pthread_cond_init(&pool->not_full, nullptr);
    pthread_cond_init(&pool->idle, nullptr);

    for (size_t i = 0; i < thread_count; i++) {
        int rc = pthread_create(&pool->threads[i], nullptr, worker, pool);
        if (rc != 0) {
            stop_and_join(pool);
            release(pool);
            errno = rc;
            return nullptr;
        }
        pool->thread_count++;
    }
    return pool;
}

static int submit(thpool *pool, thpool_func func, void *arg, bool block)
{
    if (func == nullptr) {
        errno = EINVAL;
        return -1;
    }
    pthread_mutex_lock(&pool->lock);
    while (block && pool->count == pool->capacity && !pool->stopping) {
        pthread_cond_wait(&pool->not_full, &pool->lock);
    }
    if (pool->stopping) {
        pthread_mutex_unlock(&pool->lock);
        errno = ECANCELED;
        return -1;
    }
    if (pool->count == pool->capacity) {
        pthread_mutex_unlock(&pool->lock);
        errno = EAGAIN;
        return -1;
    }
    size_t tail = (pool->head + pool->count) % pool->capacity;
    pool->queue[tail] = (task){.func = func, .arg = arg};
    pool->count++;
    pthread_cond_signal(&pool->not_empty);
    pthread_mutex_unlock(&pool->lock);
    return 0;
}

int thpool_submit(thpool *pool, thpool_func func, void *arg)
{
    return submit(pool, func, arg, false);
}

int thpool_submit_wait(thpool *pool, thpool_func func, void *arg)
{
    return submit(pool, func, arg, true);
}

void thpool_wait(thpool *pool)
{
    pthread_mutex_lock(&pool->lock);
    while (pool->count > 0 || pool->active > 0) {
        pthread_cond_wait(&pool->idle, &pool->lock);
    }
    pthread_mutex_unlock(&pool->lock);
}

size_t thpool_completed(thpool *pool)
{
    pthread_mutex_lock(&pool->lock);
    size_t done = pool->completed;
    pthread_mutex_unlock(&pool->lock);
    return done;
}

void thpool_destroy(thpool *pool)
{
    if (pool == nullptr) {
        return;
    }
    stop_and_join(pool);
    release(pool);
}
