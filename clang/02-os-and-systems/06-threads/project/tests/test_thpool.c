#define _POSIX_C_SOURCE 200809L

#include "../thpool.h"

#include <errno.h>
#include <pthread.h>
#include <stdatomic.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>

static int passed;
static int failed;

#define CHECK(cond)                                                         \
    do {                                                                    \
        if (cond) {                                                         \
            passed++;                                                       \
        } else {                                                            \
            failed++;                                                       \
            fprintf(stderr, "FAIL %s:%d: %s\n", __FILE__, __LINE__, #cond); \
        }                                                                   \
    } while (0)

#define REQUIRE(cond)                                                           \
    do {                                                                        \
        if (cond) {                                                             \
            passed++;                                                           \
        } else {                                                                \
            failed++;                                                           \
            fprintf(stderr, "FAIL %s:%d: %s\n", __FILE__, __LINE__, #cond);     \
            return;                                                             \
        }                                                                       \
    } while (0)

static void sleep_ms(long ms)
{
    struct timespec ts = {.tv_sec = ms / 1000, .tv_nsec = (ms % 1000) * 1'000'000L};
    nanosleep(&ts, nullptr);
}

static atomic_int counter;

static void bump(void *arg)
{
    (void)arg;
    atomic_fetch_add(&counter, 1);
}

typedef struct {
    pthread_mutex_t lock;
    long value;
} guarded;

static void add_to_guarded(void *arg)
{
    guarded *g = arg;
    pthread_mutex_lock(&g->lock);
    g->value += 1;
    pthread_mutex_unlock(&g->lock);
}

typedef struct {
    pthread_mutex_t lock;
    pthread_cond_t changed;
    bool open;
    int started;
} gate;

static void gate_init(gate *g)
{
    pthread_mutex_init(&g->lock, nullptr);
    pthread_cond_init(&g->changed, nullptr);
    g->open = false;
    g->started = 0;
}

static void gate_open(gate *g)
{
    pthread_mutex_lock(&g->lock);
    g->open = true;
    pthread_cond_broadcast(&g->changed);
    pthread_mutex_unlock(&g->lock);
}

static void gate_wait_started(gate *g, int count)
{
    pthread_mutex_lock(&g->lock);
    while (g->started < count) {
        pthread_cond_wait(&g->changed, &g->lock);
    }
    pthread_mutex_unlock(&g->lock);
}

static void blocked_task(void *arg)
{
    gate *g = arg;
    pthread_mutex_lock(&g->lock);
    g->started++;
    pthread_cond_broadcast(&g->changed);
    while (!g->open) {
        pthread_cond_wait(&g->changed, &g->lock);
    }
    pthread_mutex_unlock(&g->lock);
}

static void test_create_arguments(void)
{
    errno = 0;
    CHECK(thpool_create(0, 8) == nullptr);
    CHECK(errno == EINVAL);
    errno = 0;
    CHECK(thpool_create(2, 0) == nullptr);
    CHECK(errno == EINVAL);
    thpool_destroy(nullptr);

    thpool *pool = thpool_create(3, 8);
    REQUIRE(pool != nullptr);
    CHECK(thpool_completed(pool) == 0);
    thpool_wait(pool);
    errno = 0;
    CHECK(thpool_submit(pool, nullptr, nullptr) == -1);
    CHECK(errno == EINVAL);
    thpool_destroy(pool);
}

static void test_runs_every_task(void)
{
    atomic_store(&counter, 0);
    thpool *pool = thpool_create(4, 16);
    REQUIRE(pool != nullptr);
    constexpr int TASKS = 2000;
    for (int i = 0; i < TASKS; i++) {
        CHECK(thpool_submit_wait(pool, bump, nullptr) == 0);
    }
    thpool_wait(pool);
    CHECK(atomic_load(&counter) == TASKS);
    CHECK(thpool_completed(pool) == (size_t)TASKS);
    thpool_destroy(pool);
}

static void test_guarded_counter(void)
{
    guarded g = {.lock = PTHREAD_MUTEX_INITIALIZER, .value = 0};
    thpool *pool = thpool_create(8, 32);
    REQUIRE(pool != nullptr);
    for (int i = 0; i < 5000; i++) {
        CHECK(thpool_submit_wait(pool, add_to_guarded, &g) == 0);
    }
    thpool_wait(pool);
    CHECK(g.value == 5000);
    thpool_destroy(pool);
}

static int order_log[64];
static atomic_int order_count;

static void record_order(void *arg)
{
    int slot = atomic_fetch_add(&order_count, 1);
    order_log[slot] = (int)(intptr_t)arg;
}

static void test_single_thread_keeps_order(void)
{
    atomic_store(&order_count, 0);
    thpool *pool = thpool_create(1, 64);
    REQUIRE(pool != nullptr);
    for (intptr_t i = 0; i < 64; i++) {
        CHECK(thpool_submit(pool, record_order, (void *)i) == 0);
    }
    thpool_wait(pool);
    bool in_order = atomic_load(&order_count) == 64;
    for (int i = 0; i < 64 && in_order; i++) {
        in_order = order_log[i] == i;
    }
    CHECK(in_order);
    thpool_destroy(pool);
}

static void test_destroy_runs_queued_tasks(void)
{
    atomic_store(&counter, 0);
    thpool *pool = thpool_create(1, 128);
    REQUIRE(pool != nullptr);
    for (int i = 0; i < 100; i++) {
        CHECK(thpool_submit(pool, bump, nullptr) == 0);
    }
    thpool_destroy(pool);
    CHECK(atomic_load(&counter) == 100);
}

static void test_full_queue_returns_eagain(void)
{
    gate g;
    gate_init(&g);
    thpool *pool = thpool_create(1, 2);
    REQUIRE(pool != nullptr);
    CHECK(thpool_submit(pool, blocked_task, &g) == 0);
    gate_wait_started(&g, 1);

    atomic_store(&counter, 0);
    CHECK(thpool_submit(pool, bump, nullptr) == 0);
    CHECK(thpool_submit(pool, bump, nullptr) == 0);
    errno = 0;
    CHECK(thpool_submit(pool, bump, nullptr) == -1);
    CHECK(errno == EAGAIN);

    gate_open(&g);
    thpool_wait(pool);
    CHECK(atomic_load(&counter) == 2);
    CHECK(thpool_completed(pool) == 3);
    CHECK(thpool_submit(pool, bump, nullptr) == 0);
    thpool_destroy(pool);
    CHECK(atomic_load(&counter) == 3);
}

typedef struct {
    thpool *pool;
    atomic_bool returned;
    int result;
} waiter;

static void *submit_waiter(void *arg)
{
    waiter *w = arg;
    w->result = thpool_submit_wait(w->pool, bump, nullptr);
    atomic_store(&w->returned, true);
    return nullptr;
}

static void test_submit_wait_blocks_until_space(void)
{
    gate g;
    gate_init(&g);
    thpool *pool = thpool_create(1, 1);
    REQUIRE(pool != nullptr);
    CHECK(thpool_submit(pool, blocked_task, &g) == 0);
    gate_wait_started(&g, 1);
    atomic_store(&counter, 0);
    CHECK(thpool_submit(pool, bump, nullptr) == 0);

    waiter w = {.pool = pool, .returned = false, .result = -2};
    pthread_t thread;
    REQUIRE(pthread_create(&thread, nullptr, submit_waiter, &w) == 0);
    sleep_ms(100);
    CHECK(!atomic_load(&w.returned));

    gate_open(&g);
    pthread_join(thread, nullptr);
    CHECK(atomic_load(&w.returned));
    CHECK(w.result == 0);
    thpool_wait(pool);
    CHECK(atomic_load(&counter) == 2);
    thpool_destroy(pool);
}

static void test_threads_run_in_parallel(void)
{
    gate g;
    gate_init(&g);
    thpool *pool = thpool_create(4, 8);
    REQUIRE(pool != nullptr);
    alarm(30);
    for (int i = 0; i < 4; i++) {
        CHECK(thpool_submit(pool, blocked_task, &g) == 0);
    }
    gate_wait_started(&g, 4);
    CHECK(g.started == 4);
    gate_open(&g);
    thpool_wait(pool);
    alarm(0);
    thpool_destroy(pool);
}

typedef struct {
    thpool *pool;
    int depth;
} chain;

static atomic_int chain_runs;

static void chain_task(void *arg)
{
    chain *c = arg;
    atomic_fetch_add(&chain_runs, 1);
    if (c->depth > 0) {
        c->depth--;
        sleep_ms(5);
        if (thpool_submit(c->pool, chain_task, c) == -1) {
            atomic_fetch_add(&chain_runs, 1000);
        }
    }
}

static void test_task_submits_task(void)
{
    atomic_store(&chain_runs, 0);
    thpool *pool = thpool_create(2, 4);
    REQUIRE(pool != nullptr);
    chain c = {.pool = pool, .depth = 5};
    CHECK(thpool_submit(pool, chain_task, &c) == 0);
    thpool_wait(pool);
    CHECK(atomic_load(&chain_runs) == 6);
    thpool_destroy(pool);
}

static void test_repeated_create_destroy(void)
{
    atomic_store(&counter, 0);
    for (int round = 0; round < 50; round++) {
        thpool *pool = thpool_create(3, 4);
        REQUIRE(pool != nullptr);
        for (int i = 0; i < 4; i++) {
            CHECK(thpool_submit(pool, bump, nullptr) == 0);
        }
        thpool_destroy(pool);
    }
    CHECK(atomic_load(&counter) == 200);
}

int main(void)
{
    alarm(120);
    test_create_arguments();
    test_runs_every_task();
    test_guarded_counter();
    test_single_thread_keeps_order();
    test_destroy_runs_queued_tasks();
    test_full_queue_returns_eagain();
    test_submit_wait_blocks_until_space();
    test_threads_run_in_parallel();
    test_task_submits_task();
    test_repeated_create_destroy();
    printf("%d passed, %d failed\n", passed, failed);
    return failed == 0 ? 0 : 1;
}
