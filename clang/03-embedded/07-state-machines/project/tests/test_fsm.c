#include "../evq.h"
#include "../fsm.h"
#include "../kettle.h"
#include "../swtimer.h"

#include <stdio.h>
#include <string.h>

static int passed;
static int failed;

#define CHECK(cond)                                                    \
    do {                                                               \
        if (cond) {                                                    \
            passed++;                                                  \
        } else {                                                       \
            failed++;                                                  \
            printf("FAIL %s:%d: %s\n", __FILE__, __LINE__, #cond);     \
        }                                                              \
    } while (0)

static event_t ev(uint8_t id)
{
    return (event_t){ .id = id };
}

static void test_queue(void)
{
    evq_t q;
    evq_init(&q);
    event_t e;
    CHECK(!evq_pop(&q, &e));
    CHECK(evq_count(&q) == 0);
    for (uint8_t i = 0; i < EVQ_CAPACITY; i++)
        CHECK(evq_push(&q, (event_t){ .id = i, .data = (uint16_t)(i * 10) }));
    CHECK(evq_count(&q) == EVQ_CAPACITY);
    CHECK(!evq_push(&q, ev(99)));
    CHECK(!evq_push(&q, ev(98)));
    CHECK(evq_dropped(&q) == 2);
    for (uint8_t i = 0; i < EVQ_CAPACITY; i++) {
        CHECK(evq_pop(&q, &e));
        CHECK(e.id == i && e.data == i * 10);
    }
    CHECK(!evq_pop(&q, &e));
    for (int round = 0; round < 5; round++) {
        for (uint8_t i = 0; i < 5; i++)
            CHECK(evq_push(&q, ev((uint8_t)(round * 5 + i))));
        for (uint8_t i = 0; i < 5; i++) {
            CHECK(evq_pop(&q, &e));
            CHECK(e.id == round * 5 + i);
        }
    }
}

static void test_timers_oneshot(void)
{
    timer_service_t svc;
    evq_t q;
    event_t e;
    timers_init(&svc);
    evq_init(&q);
    CHECK(!timers_start(&svc, TIMER_MAX, 100, false, 7));
    CHECK(!timers_start(&svc, 0, 0, false, 7));
    CHECK(timers_start(&svc, 2, 100, false, 7));
    CHECK(timers_active(&svc, 2));
    CHECK(!timers_active(&svc, 1));
    CHECK(!timers_active(&svc, TIMER_MAX));

    timers_tick(&svc, 99, &q);
    CHECK(evq_count(&q) == 0);
    CHECK(timers_active(&svc, 2));
    timers_tick(&svc, 1, &q);
    CHECK(evq_count(&q) == 1);
    CHECK(!timers_active(&svc, 2));
    CHECK(evq_pop(&q, &e) && e.id == 7 && e.data == 2);
    timers_tick(&svc, 1000, &q);
    CHECK(evq_count(&q) == 0);

    CHECK(timers_start(&svc, 0, 500, false, 8));
    timers_stop(&svc, 0);
    CHECK(!timers_active(&svc, 0));
    timers_tick(&svc, 1000, &q);
    CHECK(evq_count(&q) == 0);
    timers_stop(&svc, 99);
}

static void test_timers_periodic(void)
{
    timer_service_t svc;
    evq_t q;
    event_t e;
    timers_init(&svc);
    evq_init(&q);
    CHECK(timers_start(&svc, 1, 100, true, 5));
    timers_tick(&svc, 100, &q);
    CHECK(evq_count(&q) == 1);
    CHECK(timers_active(&svc, 1));
    timers_tick(&svc, 50, &q);
    CHECK(evq_count(&q) == 1);
    timers_tick(&svc, 50, &q);
    CHECK(evq_count(&q) == 2);
    while (evq_pop(&q, &e))
        ;
    timers_tick(&svc, 350, &q);
    CHECK(evq_count(&q) == 3);
    timers_tick(&svc, 49, &q);
    CHECK(evq_count(&q) == 3);
    timers_tick(&svc, 1, &q);
    CHECK(evq_count(&q) == 4);
    timers_stop(&svc, 1);
}

static int log_buf[32];
static int log_len;

static void log_add(int v)
{
    if (log_len < 32)
        log_buf[log_len++] = v;
}

static void exit_a(void *ctx, const event_t *e)
{
    (void)ctx;
    (void)e;
    log_add(1);
}

static void entry_b(void *ctx, const event_t *e)
{
    (void)ctx;
    (void)e;
    log_add(3);
}

static void entry_a(void *ctx, const event_t *e)
{
    (void)ctx;
    log_add(e ? 5 : 4);
}

static void act_ab(void *ctx, const event_t *e)
{
    (void)ctx;
    (void)e;
    log_add(2);
}

static void act_self(void *ctx, const event_t *e)
{
    (void)ctx;
    (void)e;
    log_add(9);
}

static bool guard_flag(void *ctx, const event_t *e)
{
    (void)e;
    return *(bool *)ctx;
}

enum { S_A, S_B, S_COUNT };
enum { E_GO = 1, E_SELF, E_BACK, E_UNKNOWN };

static const fsm_transition test_table[] = {
    { S_A, E_GO,   guard_flag, act_ab,   S_B },
    { S_A, E_GO,   nullptr,    nullptr,  S_A },
    { S_A, E_SELF, nullptr,    act_self, S_A },
    { S_B, E_BACK, guard_flag, nullptr,  S_A },
};

static const fsm_state_hooks test_hooks[S_COUNT] = {
    [S_A] = { .entry = entry_a, .exit = exit_a },
    [S_B] = { .entry = entry_b },
};

static void test_fsm_engine(void)
{
    bool flag = false;
    fsm_t f;
    log_len = 0;
    fsm_init(&f, S_A, test_table, 4, test_hooks, S_COUNT, &flag);
    CHECK(f.state == S_A);
    CHECK(log_len == 1 && log_buf[0] == 4);

    event_t go = ev(E_GO);
    CHECK(fsm_dispatch(&f, &go) == FSM_HANDLED);
    CHECK(f.state == S_A);
    CHECK(log_len == 1);

    flag = true;
    CHECK(fsm_dispatch(&f, &go) == FSM_HANDLED);
    CHECK(f.state == S_B);
    CHECK(log_len == 4);
    CHECK(log_buf[1] == 1 && log_buf[2] == 2 && log_buf[3] == 3);

    event_t unknown = ev(E_UNKNOWN);
    CHECK(fsm_dispatch(&f, &unknown) == FSM_IGNORED);
    CHECK(f.state == S_B);
    event_t self = ev(E_SELF);
    CHECK(fsm_dispatch(&f, &self) == FSM_IGNORED);

    flag = false;
    event_t back = ev(E_BACK);
    CHECK(fsm_dispatch(&f, &back) == FSM_GUARD_REJECTED);
    CHECK(f.state == S_B);
    flag = true;
    CHECK(fsm_dispatch(&f, &back) == FSM_HANDLED);
    CHECK(f.state == S_A);
    CHECK(log_len == 5 && log_buf[4] == 5);

    log_len = 0;
    CHECK(fsm_dispatch(&f, &self) == FSM_HANDLED);
    CHECK(f.state == S_A);
    CHECK(log_len == 1 && log_buf[0] == 9);
}

static void run_ms(kettle_t *k, uint32_t total, uint32_t step)
{
    for (uint32_t t = 0; t < total; t += step)
        kettle_step(k, step);
}

static void test_kettle_basic(void)
{
    kettle_t k;
    kettle_init(&k);
    CHECK(kettle_state(&k) == ST_OFF);
    CHECK(k.power_pct == 0);
    CHECK(k.temp_dc == AMBIENT_DC);

    kettle_set_lid(&k, true);
    kettle_step(&k, 0);
    CHECK(kettle_post(&k, EV_BUTTON));
    kettle_step(&k, 0);
    CHECK(kettle_state(&k) == ST_OFF);

    kettle_set_lid(&k, false);
    kettle_step(&k, 0);
    CHECK(kettle_post(&k, EV_BUTTON));
    kettle_step(&k, 0);
    CHECK(kettle_state(&k) == ST_HEATING);
    CHECK(k.power_pct == POWER_FULL);
    CHECK(timers_active(&k.timers, TIMER_SLOT_WATCHDOG));

    CHECK(kettle_post(&k, EV_BUTTON));
    kettle_step(&k, 0);
    CHECK(kettle_state(&k) == ST_OFF);
    CHECK(k.power_pct == 0);
    CHECK(!timers_active(&k.timers, TIMER_SLOT_WATCHDOG));
    CHECK(strcmp(kettle_state_name(ST_KEEP_WARM), "KEEP_WARM") == 0);
}

static void test_kettle_boil(void)
{
    kettle_t k;
    kettle_init(&k);
    CHECK(kettle_post(&k, EV_BUTTON));
    kettle_step(&k, 0);
    CHECK(kettle_state(&k) == ST_HEATING);

    run_ms(&k, 40'000, 100);
    CHECK(kettle_state(&k) == ST_HEATING);
    CHECK(k.temp_dc == AMBIENT_DC + 400);
    run_ms(&k, 39'800, 100);
    CHECK(kettle_state(&k) == ST_HEATING);
    run_ms(&k, 200, 100);
    CHECK(kettle_state(&k) == ST_KEEP_WARM);
    CHECK(k.temp_dc == BOILING_DC);
    CHECK(k.power_pct == POWER_KEEP_WARM);
    CHECK(k.beeps == 1);
    CHECK(!timers_active(&k.timers, TIMER_SLOT_WATCHDOG));
    CHECK(timers_active(&k.timers, TIMER_SLOT_KEEP_WARM));

    run_ms(&k, KEEP_WARM_MS - 1000, 1000);
    CHECK(kettle_state(&k) == ST_KEEP_WARM);
    run_ms(&k, 1000, 1000);
    CHECK(kettle_state(&k) == ST_OFF);
    CHECK(k.power_pct == 0);
    CHECK(!timers_active(&k.timers, TIMER_SLOT_KEEP_WARM));
}

static void test_kettle_lid_and_button(void)
{
    kettle_t k;
    kettle_init(&k);
    CHECK(kettle_post(&k, EV_BUTTON));
    kettle_step(&k, 0);
    run_ms(&k, 5000, 100);
    kettle_set_lid(&k, true);
    kettle_step(&k, 100);
    CHECK(kettle_state(&k) == ST_OFF);
    CHECK(k.power_pct == 0);
    CHECK(!timers_active(&k.timers, TIMER_SLOT_WATCHDOG));

    kettle_set_lid(&k, false);
    CHECK(kettle_post(&k, EV_BUTTON));
    kettle_step(&k, 0);
    CHECK(kettle_state(&k) == ST_HEATING);
    run_ms(&k, 80'000, 100);
    CHECK(kettle_state(&k) == ST_KEEP_WARM);
    CHECK(kettle_post(&k, EV_BUTTON));
    kettle_step(&k, 0);
    CHECK(kettle_state(&k) == ST_OFF);
    CHECK(!timers_active(&k.timers, TIMER_SLOT_KEEP_WARM));
}

static void test_kettle_watchdog(void)
{
    kettle_t k;
    kettle_init(&k);
    k.sensor_stuck = true;
    CHECK(kettle_post(&k, EV_BUTTON));
    kettle_step(&k, 0);
    run_ms(&k, WATCHDOG_MS - 1000, 1000);
    CHECK(kettle_state(&k) == ST_HEATING);
    run_ms(&k, 1000, 1000);
    CHECK(kettle_state(&k) == ST_ERROR);
    CHECK(k.power_pct == 0);
    CHECK(k.beeps == ERROR_BEEPS);
    CHECK(kettle_post(&k, EV_LID_OPENED));
    CHECK(kettle_post(&k, EV_TEMP_BOILING));
    kettle_step(&k, 0);
    CHECK(kettle_state(&k) == ST_ERROR);
    CHECK(kettle_post(&k, EV_BUTTON));
    kettle_step(&k, 0);
    CHECK(kettle_state(&k) == ST_OFF);
}

static void test_kettle_event_burst(void)
{
    kettle_t k;
    kettle_init(&k);
    for (size_t i = 0; i < EVQ_CAPACITY; i++)
        CHECK(kettle_post(&k, EV_BUTTON));
    CHECK(!kettle_post(&k, EV_BUTTON));
    kettle_step(&k, 0);
    CHECK(kettle_state(&k) == ST_OFF);
    CHECK(evq_count(&k.queue) == 0);
    CHECK(evq_dropped(&k.queue) == 1);
}

int main(void)
{
    test_queue();
    test_timers_oneshot();
    test_timers_periodic();
    test_fsm_engine();
    test_kettle_basic();
    test_kettle_boil();
    test_kettle_lid_and_button();
    test_kettle_watchdog();
    test_kettle_event_burst();
    printf("%d passed, %d failed\n", passed, failed);
    return failed != 0;
}
