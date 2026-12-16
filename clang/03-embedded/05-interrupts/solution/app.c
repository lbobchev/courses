#include "app.h"

#include "irqsim.h"

volatile uint8_t uart_hw_dr;

static volatile uint64_t system_ticks;
static volatile bool timer_flag;

static uint8_t rx_buf[RX_BUF_SIZE];
static volatile size_t rx_head;
static volatile size_t rx_tail;
static volatile uint32_t rx_overflows;

void app_init(void)
{
    system_ticks = 0;
    timer_flag = false;
    rx_head = 0;
    rx_tail = 0;
    rx_overflows = 0;
    uart_hw_dr = 0;
    irq_init();
    irq_register(IRQ_TIMER, timer_isr);
    irq_register(IRQ_UART, uart_isr);
    irq_enable(IRQ_TIMER);
    irq_enable(IRQ_UART);
}

void timer_isr(void)
{
    system_ticks++;
    if (system_ticks % TIMER_FLAG_PERIOD == 0)
        timer_flag = true;
}

void uart_isr(void)
{
    uint8_t byte = uart_hw_dr;
    size_t next = (rx_tail + 1) % RX_BUF_SIZE;
    if (next == rx_head) {
        rx_overflows++;
        return;
    }
    rx_buf[rx_tail] = byte;
    rx_tail = next;
}

uint64_t app_ticks(void)
{
    bool was = irq_save_disable();
    uint64_t t = system_ticks;
    irq_restore(was);
    return t;
}

bool app_take_timer_flag(void)
{
    bool was = irq_save_disable();
    bool flag = timer_flag;
    timer_flag = false;
    irq_restore(was);
    return flag;
}

bool app_read_byte(uint8_t *out)
{
    bool was = irq_save_disable();
    bool have = rx_head != rx_tail;
    if (have) {
        *out = rx_buf[rx_head];
        rx_head = (rx_head + 1) % RX_BUF_SIZE;
    }
    irq_restore(was);
    return have;
}

size_t app_rx_count(void)
{
    bool was = irq_save_disable();
    size_t n = (rx_tail + RX_BUF_SIZE - rx_head) % RX_BUF_SIZE;
    irq_restore(was);
    return n;
}

uint32_t app_rx_overflows(void)
{
    return rx_overflows;
}
