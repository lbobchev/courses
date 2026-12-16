#ifndef MEMPOOL_H
#define MEMPOOL_H

#include <stdalign.h>
#include <stddef.h>
#include <stdint.h>

constexpr size_t POOL_BLOCK_SIZE = 32;
constexpr size_t POOL_COUNT = 16;

typedef union free_block {
    union free_block *next;
    alignas(max_align_t) uint8_t data[POOL_BLOCK_SIZE];
} free_block_t;

typedef struct {
    free_block_t blocks[POOL_COUNT];
    free_block_t *free_list;
} mempool_t;

void mempool_init(mempool_t *pool);
[[nodiscard]] void *mempool_alloc(mempool_t *pool);
bool mempool_free(mempool_t *pool, void *ptr);
size_t mempool_available(const mempool_t *pool);

#endif
