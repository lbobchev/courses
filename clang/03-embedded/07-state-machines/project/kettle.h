#ifndef KETTLE_H
#define KETTLE_H

#include "evq.h"
#include "fsm.h"
#include "swtimer.h"

enum kettle_state { ST_OFF, ST_HEATING, ST_KEEP_WARM, ST_ERROR, ST_COUNT };

enum kettle_event {
    EV_NONE,
    EV_BUTTON,
    EV_LID_OPENED,
    EV_LID_CLOSED,
    EV_TEMP_BOILING,
    EV_TIMER_WATCHDOG,
    EV_TIMER_KEEP_WARM,
};

constexpr size_t TIMER_SLOT_WATCHDOG = 0;
constexpr size_t TIMER_SLOT_KEEP_WARM = 1;

constexpr uint32_t WATCHDOG_MS = 300'000;
constexpr uint32_t KEEP_WARM_MS = 600'000;
constexpr int AMBIENT_DC = 200;
constexpr int BOILING_DC = 1000;
constexpr int POWER_FULL = 100;
constexpr int POWER_KEEP_WARM = 20;
constexpr unsigned ERROR_BEEPS = 3;

typedef struct {
    fsm_t fsm;
    evq_t queue;
    timer_service_t timers;
    int power_pct;
    int temp_dc;
    uint32_t heat_acc_ms;
    bool lid_open;
    bool sensor_stuck;
    unsigned beeps;
} kettle_t;

void kettle_init(kettle_t *k);
bool kettle_post(kettle_t *k, enum kettle_event ev);
void kettle_set_lid(kettle_t *k, bool open);
void kettle_step(kettle_t *k, uint32_t elapsed_ms);

enum kettle_state kettle_state(const kettle_t *k);
const char *kettle_state_name(enum kettle_state s);

#endif
