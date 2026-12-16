#include "uart.h"

void reg_modify(volatile uint32_t *reg, uint32_t mask, uint32_t value)
{
    uint32_t v = *reg;
    v &= ~mask;
    v |= value & mask;
    *reg = v;
}

void uart_init(uart_regs *uart, uint8_t baud_div)
{
    uart->cr = UART_CR_TX_ENABLE | UART_CR_RX_ENABLE |
               ((uint32_t)baud_div << UART_CR_BAUD_SHIFT);
}

void uart_set_baud(uart_regs *uart, uint8_t baud_div)
{
    reg_modify(&uart->cr, UART_CR_BAUD_MASK,
               (uint32_t)baud_div << UART_CR_BAUD_SHIFT);
}

bool uart_putchar(uart_regs *uart, char c)
{
    for (unsigned i = 0; i < UART_POLL_LIMIT; i++) {
        if (uart->sr & UART_SR_TX_READY) {
            uart->dr = (uint8_t)c;
            return true;
        }
    }
    return false;
}

bool uart_getchar(uart_regs *uart, char *out)
{
    for (unsigned i = 0; i < UART_POLL_LIMIT; i++) {
        if (uart->sr & UART_SR_RX_READY) {
            *out = (char)(uart->dr & 0xFFu);
            return true;
        }
    }
    return false;
}

size_t uart_puts(uart_regs *uart, const char *str)
{
    size_t sent = 0;
    while (*str) {
        if (!uart_putchar(uart, *str++))
            break;
        sent++;
    }
    return sent;
}
