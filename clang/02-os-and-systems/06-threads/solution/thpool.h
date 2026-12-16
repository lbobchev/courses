#ifndef THPOOL_H
#define THPOOL_H

#include <stddef.h>

typedef void (*thpool_func)(void *arg);

typedef struct thpool thpool;

[[nodiscard]] thpool *thpool_create(size_t thread_count, size_t queue_capacity);
[[nodiscard]] int thpool_submit(thpool *pool, thpool_func func, void *arg);
[[nodiscard]] int thpool_submit_wait(thpool *pool, thpool_func func, void *arg);
void thpool_wait(thpool *pool);
size_t thpool_completed(thpool *pool);
void thpool_destroy(thpool *pool);

#endif
