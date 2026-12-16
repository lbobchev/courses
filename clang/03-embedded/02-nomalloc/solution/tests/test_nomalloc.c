#include "../mempool.h"
#include "../ringbuf.h"

#include <stdio.h>

static int passed;
static int failed;

#define CHECK(cond)                                                    \
    do {                                                               \
        if (cond) {                                                    \
            passed++;                                                  \
        } else {                                                       \
            failed++;                                                  \
            printf("FAIL %s:%d: %s\n", __FILE__, __LINE__, #cond);     \
        }                                                              \
    } while (0)

static void test_ringbuf_basic(void)
{
    ringbuf_t rb;
    ringbuf_init(&rb);
    CHECK(ringbuf_empty(&rb));
    CHECK(!ringbuf_full(&rb));
    CHECK(ringbuf_count(&rb) == 0);

    uint8_t out = 0;
    CHECK(!ringbuf_pop(&rb, &out));

    CHECK(ringbuf_push(&rb, 10));
    CHECK(ringbuf_push(&rb, 20));
    CHECK(ringbuf_count(&rb) == 2);
    CHECK(!ringbuf_empty(&rb));
    CHECK(ringbuf_pop(&rb, &out) && out == 10);
    CHECK(ringbuf_pop(&rb, &out) && out == 20);
    CHECK(ringbuf_empty(&rb));
}

static void test_ringbuf_full(void)
{
    ringbuf_t rb;
    ringbuf_init(&rb);
    for (size_t i = 0; i < RINGBUF_SIZE - 1; i++)
        CHECK(ringbuf_push(&rb, (uint8_t)i));
    CHECK(ringbuf_full(&rb));
    CHECK(ringbuf_count(&rb) == RINGBUF_SIZE - 1);
    CHECK(!ringbuf_push(&rb, 99));
    CHECK(ringbuf_count(&rb) == RINGBUF_SIZE - 1);
}

static void test_ringbuf_wrap(void)
{
    ringbuf_t rb;
    ringbuf_init(&rb);
    uint8_t out = 0;
    for (int round = 0; round < 5; round++) {
        for (int i = 0; i < 40; i++)
            CHECK(ringbuf_push(&rb, (uint8_t)(round * 40 + i)));
        for (int i = 0; i < 40; i++) {
            CHECK(ringbuf_pop(&rb, &out));
            CHECK(out == (uint8_t)(round * 40 + i));
        }
        CHECK(ringbuf_empty(&rb));
    }
}

static void test_pool(void)
{
    mempool_t pool;
    mempool_init(&pool);
    CHECK(mempool_available(&pool) == POOL_COUNT);

    void *blocks[POOL_COUNT];
    for (size_t i = 0; i < POOL_COUNT; i++) {
        blocks[i] = mempool_alloc(&pool);
        CHECK(blocks[i] != nullptr);
        CHECK(((uintptr_t)blocks[i] % alignof(max_align_t)) == 0);
    }
    CHECK(mempool_available(&pool) == 0);
    CHECK(mempool_alloc(&pool) == nullptr);

    for (size_t i = 0; i < POOL_COUNT; i++)
        for (size_t j = i + 1; j < POOL_COUNT; j++)
            CHECK(blocks[i] != blocks[j]);

    for (size_t i = 0; i < POOL_COUNT; i++)
        CHECK(mempool_free(&pool, blocks[i]));
    CHECK(mempool_available(&pool) == POOL_COUNT);

    void *again = mempool_alloc(&pool);
    CHECK(again == blocks[POOL_COUNT - 1]);
}

static void test_pool_reject_foreign(void)
{
    mempool_t pool;
    mempool_init(&pool);
    int x;
    CHECK(!mempool_free(&pool, nullptr));
    CHECK(!mempool_free(&pool, &x));
    void *p = mempool_alloc(&pool);
    CHECK(p != nullptr);
    CHECK(!mempool_free(&pool, (char *)p + 1));
    CHECK(mempool_available(&pool) == POOL_COUNT - 1);
    CHECK(mempool_free(&pool, p));
    CHECK(mempool_available(&pool) == POOL_COUNT);
}

int main(void)
{
    test_ringbuf_basic();
    test_ringbuf_full();
    test_ringbuf_wrap();
    test_pool();
    test_pool_reject_foreign();
    printf("%d passed, %d failed\n", passed, failed);
    return failed != 0;
}
