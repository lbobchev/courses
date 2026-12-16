#include "mempool.h"

void mempool_init(mempool_t *pool)
{
    // TODO(2): link blocks[i].next to &blocks[i + 1] for every block.
    // The last block gets nullptr. Set free_list to &blocks[0].
    (void)pool;
}

void *mempool_alloc(mempool_t *pool)
{
    // TODO(3): if free_list is nullptr, return nullptr.
    // TODO(2): otherwise pop the first block and return its data member.
    (void)pool;
    return nullptr;
}

bool mempool_free(mempool_t *pool, void *ptr)
{
    // TODO(2): push the block on the free list and return true.
    // TODO(4): return false if ptr is nullptr, outside pool->blocks,
    // or not at the start of a block.
    (void)pool;
    (void)ptr;
    return false;
}

size_t mempool_available(const mempool_t *pool)
{
    // TODO(2): count the blocks on the free list.
    (void)pool;
    return 0;
}
