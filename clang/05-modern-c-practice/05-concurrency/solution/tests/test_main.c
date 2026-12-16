#include "check.h"
#include "counter.h"
#include "pool.h"
#include "spsc.h"

#include <pthread.h>
#include <stdatomic.h>
#include <stdint.h>

static void test_spsc_single_thread(void)
{
    CHECK(spsc_new(0) == nullptr);
    CHECK(spsc_new(1) == nullptr);
    CHECK(spsc_new(6) == nullptr);
    spsc *q = spsc_new(4);
    CHECK(q != nullptr);
    uint32_t v = 0;
    CHECK(!spsc_pop(q, &v));
    for (uint32_t i = 1; i <= 4; i++) {
        CHECK(spsc_push(q, i));
    }
    CHECK(!spsc_push(q, 5));
    for (uint32_t i = 1; i <= 4; i++) {
        CHECK(spsc_pop(q, &v) && v == i);
    }
    CHECK(!spsc_pop(q, &v));
    for (uint32_t round = 0; round < 100; round++) {
        CHECK(spsc_push(q, round));
        CHECK(spsc_pop(q, &v) && v == round);
    }
    spsc_free(q);
    spsc_free(nullptr);
}

#define SPSC_ITEMS 200000u

static void *producer(void *arg)
{
    spsc *q = arg;
    for (uint32_t i = 0; i < SPSC_ITEMS; i++) {
        while (!spsc_push(q, i)) {
        }
    }
    return nullptr;
}

static void test_spsc_two_threads(void)
{
    spsc *q = spsc_new(64);
    CHECK(q != nullptr);
    pthread_t t;
    CHECK(pthread_create(&t, nullptr, producer, q) == 0);
    uint64_t sum = 0;
    for (uint32_t expect = 0; expect < SPSC_ITEMS; expect++) {
        uint32_t v;
        while (!spsc_pop(q, &v)) {
        }
        CHECK(v == expect);
        sum += v;
    }
    pthread_join(t, nullptr);
    CHECK(sum == (uint64_t)SPSC_ITEMS * (SPSC_ITEMS - 1) / 2);
    spsc_free(q);
}

static void test_counter_mutex(void)
{
    CHECK(counter_mutex_run(4, 25000) == 100000ul);
    CHECK(counter_mutex_run(1, 10) == 10ul);
    CHECK(counter_mutex_run(3, 0) == 0ul);
}

static void test_counter_atomic(void)
{
    CHECK(counter_atomic_run(4, 25000) == 100000ul);
    CHECK(counter_atomic_run(8, 1000) == 8000ul);
}

#define NT 8

static const struct config *seen[NT];

static void *call_config(void *arg)
{
    seen[(uintptr_t)arg] = config_get();
    return nullptr;
}

static void test_once(void)
{
    pthread_t t[NT];
    for (uintptr_t i = 0; i < NT; i++) {
        CHECK(pthread_create(&t[i], nullptr, call_config, (void *)i) == 0);
    }
    for (int i = 0; i < NT; i++) {
        pthread_join(t[i], nullptr);
    }
    CHECK(config_init_count() == 1);
    for (int i = 0; i < NT; i++) {
        CHECK(seen[i] != nullptr && seen[i] == seen[0]);
    }
    CHECK(seen[0]->value == 42);
}

static unsigned last[4];

static void *count_local(void *arg)
{
    unsigned v = 0;
    for (int i = 0; i < 1000; i++) {
        v = tl_next();
    }
    last[(uintptr_t)arg] = v;
    return nullptr;
}

static void test_thread_local(void)
{
    CHECK(tl_next() == 1);
    CHECK(tl_next() == 2);
    pthread_t t[4];
    for (uintptr_t i = 0; i < 4; i++) {
        CHECK(pthread_create(&t[i], nullptr, count_local, (void *)i) == 0);
    }
    for (int i = 0; i < 4; i++) {
        pthread_join(t[i], nullptr);
        CHECK(last[i] == 1000);
    }
    CHECK(tl_next() == 3);
}

static atomic_ullong consumed_sum;

static void *bq_producer(void *arg)
{
    bq *q = arg;
    for (uintptr_t i = 1; i <= 5000; i++) {
        CHECK(bq_push(q, (void *)i));
    }
    return nullptr;
}

static void *bq_consumer(void *arg)
{
    bq *q = arg;
    void *item;
    while (bq_pop(q, &item)) {
        atomic_fetch_add(&consumed_sum, (unsigned long long)(uintptr_t)item);
    }
    return nullptr;
}

static void test_bounded_queue(void)
{
    bq *q = bq_new(8);
    CHECK(q != nullptr);
    pthread_t p[2];
    pthread_t c[2];
    for (int i = 0; i < 2; i++) {
        CHECK(pthread_create(&c[i], nullptr, bq_consumer, q) == 0);
        CHECK(pthread_create(&p[i], nullptr, bq_producer, q) == 0);
    }
    for (int i = 0; i < 2; i++) {
        pthread_join(p[i], nullptr);
    }
    bq_close(q);
    for (int i = 0; i < 2; i++) {
        pthread_join(c[i], nullptr);
    }
    CHECK(consumed_sum == 2ull * (5000ull * 5001ull / 2));
    void *item;
    CHECK(!bq_pop(q, &item));
    CHECK(!bq_push(q, (void *)1));
    bq_free(q);
}

static atomic_int done_tasks;

static void task_fn(void *arg)
{
    atomic_fetch_add(&done_tasks, (int)(uintptr_t)arg);
}

static void test_pool(void)
{
    pool *p = pool_new(4, 16);
    CHECK(p != nullptr);
    for (uintptr_t i = 1; i <= 1000; i++) {
        CHECK(pool_submit(p, task_fn, (void *)i));
    }
    pool_wait(p);
    CHECK(done_tasks == 1000 * 1001 / 2);
    for (int i = 0; i < 100; i++) {
        CHECK(pool_submit(p, task_fn, (void *)(uintptr_t)1));
    }
    pool_wait(p);
    CHECK(done_tasks == 1000 * 1001 / 2 + 100);
    pool_free(p);
    CHECK(pool_new(0, 4) == nullptr);
}

int main(void)
{
    RUN(test_spsc_single_thread);
    RUN(test_spsc_two_threads);
    RUN(test_counter_mutex);
    RUN(test_counter_atomic);
    RUN(test_once);
    RUN(test_thread_local);
    RUN(test_bounded_queue);
    RUN(test_pool);
    return check_summary();
}
