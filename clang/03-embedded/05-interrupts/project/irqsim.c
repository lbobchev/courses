#include "irqsim.h"

typedef struct {
    isr_func handler;
    bool pending;
    bool enabled;
    uint8_t priority;
    uint32_t trigger_tick;
    uint32_t run_count;
    uint32_t max_latency;
} irq_line;

static irq_line lines[IRQ_COUNT];
static bool global_enabled;
static uint8_t current_priority;
static unsigned depth;
static unsigned max_depth;
static uint32_t now;

[[maybe_unused]] static void dispatch(void);

void irq_init(void)
{
    for (int i = 0; i < IRQ_COUNT; i++)
        lines[i] = (irq_line){ .priority = (uint8_t)i };
    global_enabled = true;
    current_priority = IRQ_IDLE_PRIORITY;
    depth = 0;
    max_depth = 0;
    now = 0;
}

void irq_register(enum irq_id irq, isr_func handler)
{
    lines[irq].handler = handler;
}

void irq_set_priority(enum irq_id irq, uint8_t priority)
{
    lines[irq].priority = priority;
}

void irq_enable(enum irq_id irq)
{
    lines[irq].enabled = true;
    // TODO(1): call dispatch() so that a pending interrupt runs at once.
}

void irq_disable(enum irq_id irq)
{
    lines[irq].enabled = false;
}

void irq_trigger(enum irq_id irq)
{
    // TODO(1): if the line is not pending, set pending and record trigger_tick = now.
    // Then call dispatch(): the hardware runs the ISR as soon as the CPU can take it.
    (void)irq;
}

bool irq_is_pending(enum irq_id irq)
{
    return lines[irq].pending;
}

bool irq_save_disable(void)
{
    // TODO(3): return the old value of global_enabled and set it to false.
    return false;
}

void irq_restore(bool was_enabled)
{
    // TODO(3): set global_enabled to was_enabled, then call dispatch().
    (void)was_enabled;
}

bool irq_globally_enabled(void)
{
    return global_enabled;
}

void irq_advance(uint32_t ticks)
{
    now += ticks;
}

uint32_t irq_now(void)
{
    return now;
}

uint32_t irq_run_count(enum irq_id irq)
{
    return lines[irq].run_count;
}

uint32_t irq_max_latency(enum irq_id irq)
{
    return lines[irq].max_latency;
}

unsigned irq_nesting_depth(void)
{
    return depth;
}

unsigned irq_max_nesting(void)
{
    return max_depth;
}

static void dispatch(void)
{
    // TODO(2): while global_enabled:
    //   pick the pending and enabled line with the lowest priority number
    //   that is lower than current_priority (nothing found: return);
    //   update max_latency with now - trigger_tick; clear pending; count the run;
    //   set current_priority to its priority; depth++ and update max_depth;
    //   call the handler if it is not nullptr; depth--; restore current_priority.
    // A handler that calls irq_trigger() reaches dispatch() again: this gives nesting.
    (void)max_depth;
}
