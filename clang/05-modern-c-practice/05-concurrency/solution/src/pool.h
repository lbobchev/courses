#ifndef POOL_H
#define POOL_H

#include <stdbool.h>
#include <stddef.h>

typedef struct bq bq;

bq *bq_new(size_t capacity);
void bq_free(bq *q);
bool bq_push(bq *q, void *item);
bool bq_pop(bq *q, void **out);
void bq_close(bq *q);

typedef struct pool pool;
typedef void (*pool_fn)(void *arg);

pool *pool_new(unsigned workers, size_t queue_capacity);
bool pool_submit(pool *p, pool_fn fn, void *arg);
void pool_wait(pool *p);
void pool_free(pool *p);

#endif
