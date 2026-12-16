#ifndef UART_H
#define UART_H

#include <stddef.h>
#include <stdint.h>

// TODO(1): make every member volatile so the compiler does not cache or drop accesses.
typedef struct {
    uint32_t dr;
    uint32_t sr;
    uint32_t cr;
} uart_regs;

static_assert(sizeof(uart_regs) == 12);
static_assert(offsetof(uart_regs, dr) == 0x00);
static_assert(offsetof(uart_regs, sr) == 0x04);
static_assert(offsetof(uart_regs, cr) == 0x08);

constexpr uint32_t UART_SR_TX_READY = 1u << 5;
constexpr uint32_t UART_SR_RX_READY = 1u << 6;

constexpr uint32_t UART_CR_TX_ENABLE = 1u << 0;
constexpr uint32_t UART_CR_RX_ENABLE = 1u << 1;
constexpr unsigned UART_CR_BAUD_SHIFT = 8;
constexpr uint32_t UART_CR_BAUD_MASK = 0xFFu << UART_CR_BAUD_SHIFT;

constexpr unsigned UART_POLL_LIMIT = 1000;

void reg_modify(volatile uint32_t *reg, uint32_t mask, uint32_t value);

void uart_init(uart_regs *uart, uint8_t baud_div);
void uart_set_baud(uart_regs *uart, uint8_t baud_div);
[[nodiscard]] bool uart_putchar(uart_regs *uart, char c);
[[nodiscard]] bool uart_getchar(uart_regs *uart, char *out);
size_t uart_puts(uart_regs *uart, const char *str);

#endif
