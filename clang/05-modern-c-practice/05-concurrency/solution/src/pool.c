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
    if (capacity == 0) {
        return nullptr;
    }
    bq *q = calloc(1, sizeof *q);
    if (q == nullptr) {
        return nullptr;
    }
    q->items = calloc(capacity, sizeof *q->items);
    if (q->items == nullptr) {
        free(q);
        return nullptr;
    }
    q->cap = capacity;
    pthread_mutex_init(&q->lock, nullptr);
    pthread_cond_init(&q->not_empty, nullptr);
    pthread_cond_init(&q->not_full, nullptr);
    return q;
}

void bq_free(bq *q)
{
    if (q == nullptr) {
        return;
    }
    pthread_mutex_destroy(&q->lock);
    pthread_cond_destroy(&q->not_empty);
    pthread_cond_destroy(&q->not_full);
    free(q->items);
    free(q);
}

bool bq_push(bq *q, void *item)
{
    pthread_mutex_lock(&q->lock);
    while (q->count == q->cap && !q->closed) {
        pthread_cond_wait(&q->not_full, &q->lock);
    }
    if (q->closed) {
        pthread_mutex_unlock(&q->lock);
        return false;
    }
    q->items[(q->head + q->count) % q->cap] = item;
    q->count++;
    pthread_cond_signal(&q->not_empty);
    pthread_mutex_unlock(&q->lock);
    return true;
}

bool bq_pop(bq *q, void **out)
{
    pthread_mutex_lock(&q->lock);
    while (q->count == 0 && !q->closed) {
        pthread_cond_wait(&q->not_empty, &q->lock);
    }
    if (q->count == 0) {
        pthread_mutex_unlock(&q->lock);
        return false;
    }
    *out = q->items[q->head];
    q->head = (q->head + 1) % q->cap;
    q->count--;
    pthread_cond_signal(&q->not_full);
    pthread_mutex_unlock(&q->lock);
    return true;
}

void bq_close(bq *q)
{
    pthread_mutex_lock(&q->lock);
    q->closed = true;
    pthread_cond_broadcast(&q->not_empty);
    pthread_cond_broadcast(&q->not_full);
    pthread_mutex_unlock(&q->lock);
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

static void *worker(void *arg)
{
    pool *p = arg;
    void *item;
    while (bq_pop(p->queue, &item)) {
        task *t = item;
        t->fn(t->arg);
        free(t);
        pthread_mutex_lock(&p->lock);
        if (--p->pending == 0) {
            pthread_cond_broadcast(&p->idle);
        }
        pthread_mutex_unlock(&p->lock);
    }
    return nullptr;
}

pool *pool_new(unsigned workers, size_t queue_capacity)
{
    if (workers == 0) {
        return nullptr;
    }
    pool *p = calloc(1, sizeof *p);
    if (p == nullptr) {
        return nullptr;
    }
    p->queue = bq_new(queue_capacity);
    p->threads = calloc(workers, sizeof *p->threads);
    if (p->queue == nullptr || p->threads == nullptr) {
        bq_free(p->queue);
        free(p->threads);
        free(p);
        return nullptr;
    }
    pthread_mutex_init(&p->lock, nullptr);
    pthread_cond_init(&p->idle, nullptr);
    for (; p->nthreads < workers; p->nthreads++) {
        if (pthread_create(&p->threads[p->nthreads], nullptr, worker, p) != 0) {
            break;
        }
    }
    if (p->nthreads == 0) {
        pool_free(p);
        return nullptr;
    }
    return p;
}

bool pool_submit(pool *p, pool_fn fn, void *arg)
{
    task *t = malloc(sizeof *t);
    if (t == nullptr) {
        return false;
    }
    *t = (task){fn, arg};
    pthread_mutex_lock(&p->lock);
    p->pending++;
    pthread_mutex_unlock(&p->lock);
    if (!bq_push(p->queue, t)) {
        pthread_mutex_lock(&p->lock);
        p->pending--;
        pthread_mutex_unlock(&p->lock);
        free(t);
        return false;
    }
    return true;
}

void pool_wait(pool *p)
{
    pthread_mutex_lock(&p->lock);
    while (p->pending > 0) {
        pthread_cond_wait(&p->idle, &p->lock);
    }
    pthread_mutex_unlock(&p->lock);
}

void pool_free(pool *p)
{
    if (p == nullptr) {
        return;
    }
    bq_close(p->queue);
    for (unsigned i = 0; i < p->nthreads; i++) {
        pthread_join(p->threads[i], nullptr);
    }
    void *left;
    while (bq_pop(p->queue, &left)) {
        free(left);
    }
    bq_free(p->queue);
    pthread_mutex_destroy(&p->lock);
    pthread_cond_destroy(&p->idle);
    free(p->threads);
    free(p);
}
