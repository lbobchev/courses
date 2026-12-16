#include "swtimer.h"

void timers_init(timer_service_t *svc)
{
    *svc = (timer_service_t){};
}

bool timers_start(timer_service_t *svc, size_t slot, uint32_t ms, bool periodic, uint8_t event)
{
    // TODO(2): return false if slot >= TIMER_MAX or ms == 0.
    // Otherwise fill the slot: active, periodic, period_ms = ms, remaining_ms = ms, event. Return true.
    (void)svc;
    (void)slot;
    (void)ms;
    (void)periodic;
    (void)event;
    return false;
}

void timers_stop(timer_service_t *svc, size_t slot)
{
    // TODO(2): clear active for a valid slot.
    (void)svc;
    (void)slot;
}

bool timers_active(const timer_service_t *svc, size_t slot)
{
    // TODO(2): true for a valid slot that is active.
    (void)svc;
    (void)slot;
    return false;
}

void timers_tick(timer_service_t *svc, uint32_t elapsed_ms, evq_t *q)
{
    // TODO(2): for each active timer:
    //   elapsed < remaining: remaining -= elapsed.
    //   Otherwise let over = elapsed - remaining. Push event { .id = event, .data = slot }.
    //   One-shot: clear active. Periodic: push 1 + over / period events in total,
    //   and set remaining = period - over % period.
    (void)svc;
    (void)elapsed_ms;
    (void)q;
}
