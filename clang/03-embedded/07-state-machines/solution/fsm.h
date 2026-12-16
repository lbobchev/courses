#ifndef FSM_H
#define FSM_H

#include "evq.h"

typedef bool (*fsm_guard)(void *ctx, const event_t *ev);
typedef void (*fsm_action)(void *ctx, const event_t *ev);

typedef struct {
    uint8_t state;
    uint8_t event;
    fsm_guard guard;
    fsm_action action;
    uint8_t next;
} fsm_transition;

typedef struct {
    fsm_action entry;
    fsm_action exit;
} fsm_state_hooks;

typedef struct {
    uint8_t state;
    const fsm_transition *table;
    size_t table_len;
    const fsm_state_hooks *hooks;
    size_t state_count;
    void *ctx;
} fsm_t;

typedef enum {
    FSM_HANDLED,
    FSM_IGNORED,
    FSM_GUARD_REJECTED,
} fsm_result;

void fsm_init(fsm_t *fsm, uint8_t initial, const fsm_transition *table, size_t table_len,
              const fsm_state_hooks *hooks, size_t state_count, void *ctx);
fsm_result fsm_dispatch(fsm_t *fsm, const event_t *ev);

#endif
