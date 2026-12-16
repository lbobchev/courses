#include "fsm.h"

static void run(fsm_action fn, void *ctx, const event_t *ev)
{
    if (fn)
        fn(ctx, ev);
}

void fsm_init(fsm_t *fsm, uint8_t initial, const fsm_transition *table, size_t table_len,
              const fsm_state_hooks *hooks, size_t state_count, void *ctx)
{
    *fsm = (fsm_t){
        .state = initial,
        .table = table,
        .table_len = table_len,
        .hooks = hooks,
        .state_count = state_count,
        .ctx = ctx,
    };
    if (hooks && initial < state_count)
        run(hooks[initial].entry, ctx, nullptr);
}

fsm_result fsm_dispatch(fsm_t *fsm, const event_t *ev)
{
    bool row_seen = false;
    for (size_t i = 0; i < fsm->table_len; i++) {
        const fsm_transition *t = &fsm->table[i];
        if (t->state != fsm->state || t->event != ev->id)
            continue;
        row_seen = true;
        if (t->guard && !t->guard(fsm->ctx, ev))
            continue;

        if (t->next == fsm->state) {
            run(t->action, fsm->ctx, ev);
            return FSM_HANDLED;
        }
        uint8_t old = fsm->state;
        if (fsm->hooks && old < fsm->state_count)
            run(fsm->hooks[old].exit, fsm->ctx, ev);
        run(t->action, fsm->ctx, ev);
        fsm->state = t->next;
        if (fsm->hooks && t->next < fsm->state_count)
            run(fsm->hooks[t->next].entry, fsm->ctx, ev);
        return FSM_HANDLED;
    }
    return row_seen ? FSM_GUARD_REJECTED : FSM_IGNORED;
}
