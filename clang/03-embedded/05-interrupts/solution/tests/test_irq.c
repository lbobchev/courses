#include "../app.h"
#include "../irqsim.h"

#include <stdio.h>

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

static int order[16];
static int order_len;

static void note(int v)
{
    if (order_len < 16)
        order[order_len++] = v;
}

static void timer_logger(void)
{
    note(10);
}

static void uart_logger(void)
{
    note(20);
}

static void uart_triggers_timer(void)
{
    note(21);
    irq_trigger(IRQ_TIMER);
    note(22);
}

static void timer_triggers_uart(void)
{
    note(11);
    irq_trigger(IRQ_UART);
    note(12);
}

static void fresh(void)
{
    irq_init();
    order_len = 0;
}

static void test_basic(void)
{
    fresh();
    irq_register(IRQ_TIMER, timer_logger);
    irq_trigger(IRQ_TIMER);
    CHECK(order_len == 0);
    CHECK(irq_is_pending(IRQ_TIMER));
    CHECK(irq_run_count(IRQ_TIMER) == 0);

    irq_enable(IRQ_TIMER);
    CHECK(order_len == 1 && order[0] == 10);
    CHECK(!irq_is_pending(IRQ_TIMER));
    CHECK(irq_run_count(IRQ_TIMER) == 1);

    irq_disable(IRQ_TIMER);
    irq_trigger(IRQ_TIMER);
    CHECK(order_len == 1);
    CHECK(irq_is_pending(IRQ_TIMER));
}

static void test_priority_order(void)
{
    fresh();
    irq_register(IRQ_TIMER, timer_logger);
    irq_register(IRQ_UART, uart_logger);
    bool was = irq_save_disable();
    irq_enable(IRQ_TIMER);
    irq_enable(IRQ_UART);
    irq_trigger(IRQ_UART);
    irq_trigger(IRQ_TIMER);
    CHECK(order_len == 0);
    irq_restore(was);
    CHECK(order_len == 2);
    CHECK(order[0] == 10 && order[1] == 20);
}

static void test_priority_change(void)
{
    fresh();
    irq_register(IRQ_TIMER, timer_logger);
    irq_register(IRQ_UART, uart_logger);
    irq_set_priority(IRQ_UART, 0);
    irq_set_priority(IRQ_TIMER, 5);
    bool was = irq_save_disable();
    irq_enable(IRQ_TIMER);
    irq_enable(IRQ_UART);
    irq_trigger(IRQ_TIMER);
    irq_trigger(IRQ_UART);
    irq_restore(was);
    CHECK(order_len == 2 && order[0] == 20 && order[1] == 10);
}

static void test_nesting(void)
{
    fresh();
    irq_register(IRQ_TIMER, timer_logger);
    irq_register(IRQ_UART, uart_triggers_timer);
    irq_enable(IRQ_TIMER);
    irq_enable(IRQ_UART);
    irq_trigger(IRQ_UART);
    CHECK(order_len == 3);
    CHECK(order[0] == 21 && order[1] == 10 && order[2] == 22);
    CHECK(irq_max_nesting() == 2);
    CHECK(irq_nesting_depth() == 0);
}

static void test_no_preempt_by_lower(void)
{
    fresh();
    irq_register(IRQ_TIMER, timer_triggers_uart);
    irq_register(IRQ_UART, uart_logger);
    irq_enable(IRQ_TIMER);
    irq_enable(IRQ_UART);
    irq_trigger(IRQ_TIMER);
    CHECK(order_len == 3);
    CHECK(order[0] == 11 && order[1] == 12 && order[2] == 20);
    CHECK(irq_max_nesting() == 1);
}

static void test_critical_section(void)
{
    fresh();
    irq_register(IRQ_TIMER, timer_logger);
    irq_enable(IRQ_TIMER);
    CHECK(irq_globally_enabled());
    bool outer = irq_save_disable();
    CHECK(outer);
    CHECK(!irq_globally_enabled());
    bool inner = irq_save_disable();
    CHECK(!inner);
    irq_trigger(IRQ_TIMER);
    CHECK(order_len == 0);
    irq_restore(inner);
    CHECK(!irq_globally_enabled());
    CHECK(order_len == 0);
    irq_restore(outer);
    CHECK(irq_globally_enabled());
    CHECK(order_len == 1);
}

static void test_latency(void)
{
    fresh();
    irq_register(IRQ_TIMER, timer_logger);
    irq_enable(IRQ_TIMER);
    CHECK(irq_max_latency(IRQ_TIMER) == 0);
    irq_trigger(IRQ_TIMER);
    CHECK(irq_max_latency(IRQ_TIMER) == 0);
    bool was = irq_save_disable();
    irq_advance(3);
    irq_trigger(IRQ_TIMER);
    irq_advance(4);
    irq_restore(was);
    CHECK(irq_max_latency(IRQ_TIMER) == 4);
    irq_trigger(IRQ_TIMER);
    CHECK(irq_max_latency(IRQ_TIMER) == 4);
    CHECK(irq_now() == 7);
}

static void test_timer_isr(void)
{
    app_init();
    CHECK(app_ticks() == 0);
    CHECK(!app_take_timer_flag());
    for (int i = 0; i < 4; i++)
        irq_trigger(IRQ_TIMER);
    CHECK(app_ticks() == 4);
    CHECK(!app_take_timer_flag());
    irq_trigger(IRQ_TIMER);
    CHECK(app_ticks() == 5);
    CHECK(app_take_timer_flag());
    CHECK(!app_take_timer_flag());
    for (int i = 0; i < 5; i++)
        irq_trigger(IRQ_TIMER);
    CHECK(app_take_timer_flag());
    CHECK(irq_globally_enabled());
}

static void test_uart_isr(void)
{
    app_init();
    uint8_t b = 0;
    CHECK(!app_read_byte(&b));
    uart_hw_dr = 'x';
    irq_trigger(IRQ_UART);
    uart_hw_dr = 'y';
    irq_trigger(IRQ_UART);
    CHECK(app_rx_count() == 2);
    CHECK(app_read_byte(&b) && b == 'x');
    CHECK(app_read_byte(&b) && b == 'y');
    CHECK(!app_read_byte(&b));
    CHECK(app_rx_overflows() == 0);
    CHECK(irq_globally_enabled());
}

static void test_uart_overflow(void)
{
    app_init();
    for (size_t i = 0; i < RX_BUF_SIZE + 3; i++) {
        uart_hw_dr = (uint8_t)i;
        irq_trigger(IRQ_UART);
    }
    CHECK(app_rx_count() == RX_BUF_SIZE - 1);
    CHECK(app_rx_overflows() == 4);
    uint8_t b = 0xFF;
    CHECK(app_read_byte(&b) && b == 0);
    CHECK(app_rx_count() == RX_BUF_SIZE - 2);
}

static void test_uart_while_masked(void)
{
    app_init();
    bool was = irq_save_disable();
    uart_hw_dr = 'q';
    irq_trigger(IRQ_UART);
    uint8_t b;
    CHECK(app_rx_count() == 0);
    irq_restore(was);
    CHECK(app_read_byte(&b) && b == 'q');
}

int main(void)
{
    test_basic();
    test_priority_order();
    test_priority_change();
    test_nesting();
    test_no_preempt_by_lower();
    test_critical_section();
    test_latency();
    test_timer_isr();
    test_uart_isr();
    test_uart_overflow();
    test_uart_while_masked();
    printf("%d passed, %d failed\n", passed, failed);
    return failed != 0;
}
