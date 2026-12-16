#ifndef IRQSIM_H
#define IRQSIM_H

#include <stdint.h>

enum irq_id { IRQ_TIMER, IRQ_UART, IRQ_COUNT };

constexpr uint8_t IRQ_IDLE_PRIORITY = 255;

typedef void (*isr_func)(void);

void irq_init(void);
void irq_register(enum irq_id irq, isr_func handler);
void irq_set_priority(enum irq_id irq, uint8_t priority);
void irq_enable(enum irq_id irq);
void irq_disable(enum irq_id irq);
void irq_trigger(enum irq_id irq);
bool irq_is_pending(enum irq_id irq);

bool irq_save_disable(void);
void irq_restore(bool was_enabled);
bool irq_globally_enabled(void);

void irq_advance(uint32_t ticks);
uint32_t irq_now(void);
uint32_t irq_run_count(enum irq_id irq);
uint32_t irq_max_latency(enum irq_id irq);
unsigned irq_nesting_depth(void);
unsigned irq_max_nesting(void);

#endif
