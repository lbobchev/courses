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
    // TODO(4): increment system_ticks. Set timer_flag when system_ticks is a multiple of TIMER_FLAG_PERIOD.
}

void uart_isr(void)
{
    // TODO(5): read uart_hw_dr once. Push it in rx_buf (one slot stays unused).
    // If the buffer is full, increment rx_overflows and drop the byte.
    (void)rx_buf;
}

uint64_t app_ticks(void)
{
    // TODO(6): read system_ticks inside a critical section (irq_save_disable / irq_restore).
    return 99;
}

bool app_take_timer_flag(void)
{
    // TODO(6): return timer_flag and clear it, inside one critical section.
    return true;
}

bool app_read_byte(uint8_t *out)
{
    // TODO(7): inside a critical section pop one byte from rx_buf into *out.
    // Return false when the buffer is empty.
    (void)out;
    return true;
}

size_t app_rx_count(void)
{
    // TODO(7): the number of bytes in rx_buf, computed inside a critical section.
    return 99;
}

uint32_t app_rx_overflows(void)
{
    return rx_overflows;
}
