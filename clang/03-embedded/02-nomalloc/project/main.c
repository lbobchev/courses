#include "mempool.h"
#include "ringbuf.h"

#include <stdio.h>

int main(void)
{
    ringbuf_t rb;
    ringbuf_init(&rb);

    for (int i = 0; i < 63; i++)
        (void)ringbuf_push(&rb, (uint8_t)i);

    printf("Ringbuf full: %d\n", ringbuf_full(&rb));
    printf("Ringbuf count: %zu\n", ringbuf_count(&rb));

    for (int i = 0; i < 10; i++) {
        uint8_t byte;
        if (ringbuf_pop(&rb, &byte))
            printf("Popped: %d\n", byte);
    }

    mempool_t pool;
    mempool_init(&pool);
    printf("Pool available: %zu\n", mempool_available(&pool));

    void *p1 = mempool_alloc(&pool);
    void *p2 = mempool_alloc(&pool);
    printf("Allocated: %p, %p\n", p1, p2);
    printf("Pool available: %zu\n", mempool_available(&pool));

    (void)mempool_free(&pool, p1);
    (void)mempool_free(&pool, p2);
    printf("After free: %zu\n", mempool_available(&pool));
    return 0;
}
