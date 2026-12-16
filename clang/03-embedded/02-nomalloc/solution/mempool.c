#include "mempool.h"

void mempool_init(mempool_t *pool)
{
    for (size_t i = 0; i < POOL_COUNT - 1; i++)
        pool->blocks[i].next = &pool->blocks[i + 1];
    pool->blocks[POOL_COUNT - 1].next = nullptr;
    pool->free_list = &pool->blocks[0];
}

void *mempool_alloc(mempool_t *pool)
{
    if (!pool->free_list)
        return nullptr;
    free_block_t *block = pool->free_list;
    pool->free_list = block->next;
    return block->data;
}

bool mempool_free(mempool_t *pool, void *ptr)
{
    if (!ptr)
        return false;
    uintptr_t base = (uintptr_t)&pool->blocks[0];
    uintptr_t addr = (uintptr_t)ptr;
    if (addr < base || addr >= base + sizeof pool->blocks)
        return false;
    if ((addr - base) % sizeof(free_block_t) != 0)
        return false;
    free_block_t *block = ptr;
    block->next = pool->free_list;
    pool->free_list = block;
    return true;
}

size_t mempool_available(const mempool_t *pool)
{
    size_t count = 0;
    for (const free_block_t *fb = pool->free_list; fb; fb = fb->next)
        count++;
    return count;
}
