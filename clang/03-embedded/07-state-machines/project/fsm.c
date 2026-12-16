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
    // TODO(3): walk the table. A row matches when row.state == fsm->state and row.event == ev->id.
    // If the row has a guard that returns false, remember that a row was seen and keep searching.
    // On a match:
    //   next == current state: run only the action (internal transition), return FSM_HANDLED.
    //   otherwise run exit hook of the old state, the action, set the state, run the entry hook of the new state.
    // No match: FSM_GUARD_REJECTED if a row was seen, else FSM_IGNORED.
    // Use run() so that a nullptr action or hook is skipped.
    (void)fsm;
    (void)ev;
    (void)run;
    return FSM_HANDLED;
}
