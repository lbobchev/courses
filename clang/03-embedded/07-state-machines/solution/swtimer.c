#include "swtimer.h"

void timers_init(timer_service_t *svc)
{
    *svc = (timer_service_t){};
}

bool timers_start(timer_service_t *svc, size_t slot, uint32_t ms, bool periodic, uint8_t event)
{
    if (slot >= TIMER_MAX || ms == 0)
        return false;
    svc->timers[slot] = (swtimer_t){
        .active = true,
        .periodic = periodic,
        .period_ms = ms,
        .remaining_ms = ms,
        .event = event,
    };
    return true;
}

void timers_stop(timer_service_t *svc, size_t slot)
{
    if (slot < TIMER_MAX)
        svc->timers[slot].active = false;
}

bool timers_active(const timer_service_t *svc, size_t slot)
{
    return slot < TIMER_MAX && svc->timers[slot].active;
}

void timers_tick(timer_service_t *svc, uint32_t elapsed_ms, evq_t *q)
{
    for (size_t slot = 0; slot < TIMER_MAX; slot++) {
        swtimer_t *t = &svc->timers[slot];
        if (!t->active)
            continue;
        if (elapsed_ms < t->remaining_ms) {
            t->remaining_ms -= elapsed_ms;
            continue;
        }
        uint32_t over = elapsed_ms - t->remaining_ms;
        event_t ev = { .id = t->event, .data = (uint16_t)slot };
        if (!t->periodic) {
            t->active = false;
            (void)evq_push(q, ev);
            continue;
        }
        uint32_t fires = 1 + over / t->period_ms;
        for (uint32_t i = 0; i < fires; i++)
            (void)evq_push(q, ev);
        t->remaining_ms = t->period_ms - over % t->period_ms;
    }
}
