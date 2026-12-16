#ifndef SWTIMER_H
#define SWTIMER_H

#include "evq.h"

constexpr size_t TIMER_MAX = 4;

typedef struct {
    bool active;
    bool periodic;
    uint32_t period_ms;
    uint32_t remaining_ms;
    uint8_t event;
} swtimer_t;

typedef struct {
    swtimer_t timers[TIMER_MAX];
} timer_service_t;

void timers_init(timer_service_t *svc);
bool timers_start(timer_service_t *svc, size_t slot, uint32_t ms, bool periodic, uint8_t event);
void timers_stop(timer_service_t *svc, size_t slot);
bool timers_active(const timer_service_t *svc, size_t slot);
void timers_tick(timer_service_t *svc, uint32_t elapsed_ms, evq_t *q);

#endif
