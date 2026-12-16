#include "kettle.h"

static bool guard_lid_closed(void *ctx, const event_t *ev)
{
    (void)ev;
    const kettle_t *k = ctx;
    return !k->lid_open;
}

static void entry_off(void *ctx, const event_t *ev)
{
    (void)ev;
    kettle_t *k = ctx;
    k->power_pct = 0;
}

static void entry_heating(void *ctx, const event_t *ev)
{
    (void)ev;
    kettle_t *k = ctx;
    k->power_pct = POWER_FULL;
    (void)timers_start(&k->timers, TIMER_SLOT_WATCHDOG, WATCHDOG_MS, false, EV_TIMER_WATCHDOG);
}

static void exit_heating(void *ctx, const event_t *ev)
{
    (void)ev;
    kettle_t *k = ctx;
    timers_stop(&k->timers, TIMER_SLOT_WATCHDOG);
}

static void entry_keep_warm(void *ctx, const event_t *ev)
{
    (void)ev;
    kettle_t *k = ctx;
    k->power_pct = POWER_KEEP_WARM;
    k->beeps++;
    (void)timers_start(&k->timers, TIMER_SLOT_KEEP_WARM, KEEP_WARM_MS, false, EV_TIMER_KEEP_WARM);
}

static void exit_keep_warm(void *ctx, const event_t *ev)
{
    (void)ev;
    kettle_t *k = ctx;
    timers_stop(&k->timers, TIMER_SLOT_KEEP_WARM);
}

static void entry_error(void *ctx, const event_t *ev)
{
    (void)ev;
    kettle_t *k = ctx;
    k->power_pct = 0;
    k->beeps += ERROR_BEEPS;
}

static const fsm_state_hooks kettle_hooks[ST_COUNT] = {
    [ST_OFF] = { .entry = entry_off },
    [ST_HEATING] = { .entry = entry_heating, .exit = exit_heating },
    [ST_KEEP_WARM] = { .entry = entry_keep_warm, .exit = exit_keep_warm },
    [ST_ERROR] = { .entry = entry_error },
};

static const fsm_transition kettle_table[] = {
    { ST_OFF,       EV_BUTTON,           guard_lid_closed, nullptr, ST_HEATING },
    { ST_HEATING,   EV_BUTTON,           nullptr,          nullptr, ST_OFF },
    { ST_HEATING,   EV_LID_OPENED,       nullptr,          nullptr, ST_OFF },
    { ST_HEATING,   EV_TEMP_BOILING,     nullptr,          nullptr, ST_KEEP_WARM },
    { ST_HEATING,   EV_TIMER_WATCHDOG,   nullptr,          nullptr, ST_ERROR },
    { ST_KEEP_WARM, EV_BUTTON,           nullptr,          nullptr, ST_OFF },
    { ST_KEEP_WARM, EV_LID_OPENED,       nullptr,          nullptr, ST_OFF },
    { ST_KEEP_WARM, EV_TIMER_KEEP_WARM,  nullptr,          nullptr, ST_OFF },
    { ST_ERROR,     EV_BUTTON,           nullptr,          nullptr, ST_OFF },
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
    timers_tick(&k->timers, elapsed_ms, &k->queue);

    if (k->power_pct == POWER_FULL && !k->sensor_stuck) {
        k->heat_acc_ms += elapsed_ms;
        k->temp_dc += (int)(k->heat_acc_ms / 100);
        k->heat_acc_ms %= 100;
        if (k->temp_dc >= BOILING_DC) {
            k->temp_dc = BOILING_DC;
            (void)kettle_post(k, EV_TEMP_BOILING);
        }
    }

    event_t ev;
    while (evq_pop(&k->queue, &ev))
        (void)fsm_dispatch(&k->fsm, &ev);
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
