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

static void dispatch(void);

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
    dispatch();
}

void irq_disable(enum irq_id irq)
{
    lines[irq].enabled = false;
}

void irq_trigger(enum irq_id irq)
{
    if (!lines[irq].pending) {
        lines[irq].pending = true;
        lines[irq].trigger_tick = now;
    }
    dispatch();
}

bool irq_is_pending(enum irq_id irq)
{
    return lines[irq].pending;
}

bool irq_save_disable(void)
{
    bool was = global_enabled;
    global_enabled = false;
    return was;
}

void irq_restore(bool was_enabled)
{
    global_enabled = was_enabled;
    dispatch();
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
    while (global_enabled) {
        int best = -1;
        for (int i = 0; i < IRQ_COUNT; i++) {
            if (!lines[i].pending || !lines[i].enabled)
                continue;
            if (lines[i].priority >= current_priority)
                continue;
            if (best < 0 || lines[i].priority < lines[best].priority)
                best = i;
        }
        if (best < 0)
            return;

        irq_line *line = &lines[best];
        uint32_t latency = now - line->trigger_tick;
        if (latency > line->max_latency)
            line->max_latency = latency;
        line->pending = false;
        line->run_count++;

        uint8_t outer = current_priority;
        current_priority = line->priority;
        depth++;
        if (depth > max_depth)
            max_depth = depth;
        if (line->handler)
            line->handler();
        depth--;
        current_priority = outer;
    }
}
