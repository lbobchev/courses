#include "uart.h"

void reg_modify(volatile uint32_t *reg, uint32_t mask, uint32_t value)
{
    // TODO(2): read *reg once, clear the bits in mask, set (value & mask), write once.
    (void)reg;
    (void)mask;
    (void)value;
}

void uart_init(uart_regs *uart, uint8_t baud_div)
{
    // TODO(3): write CR once: TX_ENABLE | RX_ENABLE | (baud_div << UART_CR_BAUD_SHIFT).
    (void)uart;
    (void)baud_div;
}

void uart_set_baud(uart_regs *uart, uint8_t baud_div)
{
    // TODO(4): change only the baud field of CR with reg_modify.
    (void)uart;
    (void)baud_div;
}

bool uart_putchar(uart_regs *uart, char c)
{
    // TODO(5): poll SR up to UART_POLL_LIMIT times for TX_READY.
    // When it is set, write (uint8_t)c to DR and return true. After the limit return false.
    (void)uart;
    (void)c;
    return false;
}

bool uart_getchar(uart_regs *uart, char *out)
{
    // TODO(6): poll SR up to UART_POLL_LIMIT times for RX_READY.
    // When it is set, store DR & 0xFF in *out and return true. After the limit return false.
    (void)uart;
    (void)out;
    return false;
}

size_t uart_puts(uart_regs *uart, const char *str)
{
    // TODO(7): send each character with uart_putchar. Stop at the first failure.
    // Return the number of characters sent.
    (void)uart;
    (void)str;
    return 99;
}
