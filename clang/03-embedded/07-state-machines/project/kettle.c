#include "kettle.h"

[[maybe_unused]] static bool guard_lid_closed(void *ctx, const event_t *ev)
{
    // TODO(5): return true when the lid is closed (kettle_t::lid_open is false).
    (void)ctx;
    (void)ev;
    return true;
}

static void entry_off(void *ctx, const event_t *ev)
{
    // TODO(5): power_pct = 0.
    (void)ctx;
    (void)ev;
}

static void entry_heating(void *ctx, const event_t *ev)
{
    // TODO(5): power_pct = POWER_FULL; start the watchdog timer (TIMER_SLOT_WATCHDOG, WATCHDOG_MS, one-shot, EV_TIMER_WATCHDOG).
    (void)ctx;
    (void)ev;
}

static void exit_heating(void *ctx, const event_t *ev)
{
    // TODO(5): stop the watchdog timer.
    (void)ctx;
    (void)ev;
}

static void entry_keep_warm(void *ctx, const event_t *ev)
{
    // TODO(5): power_pct = POWER_KEEP_WARM; one more beep; start the keep-warm timer (KEEP_WARM_MS, one-shot, EV_TIMER_KEEP_WARM).
    (void)ctx;
    (void)ev;
}

static void exit_keep_warm(void *ctx, const event_t *ev)
{
    // TODO(5): stop the keep-warm timer.
    (void)ctx;
    (void)ev;
}

static void entry_error(void *ctx, const event_t *ev)
{
    // TODO(5): power_pct = 0; add ERROR_BEEPS to beeps.
    (void)ctx;
    (void)ev;
}

static const fsm_state_hooks kettle_hooks[ST_COUNT] = {
    [ST_OFF] = { .entry = entry_off },
    [ST_HEATING] = { .entry = entry_heating, .exit = exit_heating },
    [ST_KEEP_WARM] = { .entry = entry_keep_warm, .exit = exit_keep_warm },
    [ST_ERROR] = { .entry = entry_error },
};

static const fsm_transition kettle_table[] = {
    // TODO(4): add one row for each transition of the diagram in NOTES.md:
    // { state, event, guard, action, next }.
    { ST_ERROR, EV_NONE, nullptr, nullptr, ST_ERROR },
};

void kettle_init(kettle_t *k)
{
    *k = (kettle_t){ .temp_dc = AMBIENT_DC };
    evq_init(&k->queue);
    timers_init(&k->timers);
    fsm_init(&k->fsm, ST_OFF, kettle_table, sizeof kettle_table / sizeof kettle_table[0],
             kettle_hooks, ST_COUNT, k);
}

bool kettle_post(kettle_t *k, enum kettle_event ev)
{
    return evq_push(&k->queue, (event_t){ .id = (uint8_t)ev });
}

void kettle_set_lid(kettle_t *k, bool open)
{
    k->lid_open = open;
    (void)kettle_post(k, open ? EV_LID_OPENED : EV_LID_CLOSED);
}

void kettle_step(kettle_t *k, uint32_t elapsed_ms)
{
    // TODO(6): 1. timers_tick(&k->timers, elapsed_ms, &k->queue).
    // 2. While power_pct == POWER_FULL and the sensor is not stuck: heat_acc_ms += elapsed_ms;
    //    temp_dc += heat_acc_ms / 100; heat_acc_ms %= 100. At BOILING_DC or more: set temp_dc = BOILING_DC
    //    and post EV_TEMP_BOILING.
    // 3. Pop every event from the queue and call fsm_dispatch for it.
    (void)k;
    (void)elapsed_ms;
}

enum kettle_state kettle_state(const kettle_t *k)
{
    return (enum kettle_state)k->fsm.state;
}

const char *kettle_state_name(enum kettle_state s)
{
    switch (s) {
    case ST_OFF:
        return "OFF";
    case ST_HEATING:
        return "HEATING";
    case ST_KEEP_WARM:
        return "KEEP_WARM";
    case ST_ERROR:
        return "ERROR";
    case ST_COUNT:
        break;
    }
    return "?";
}
