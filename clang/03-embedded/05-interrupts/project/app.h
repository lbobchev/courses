#ifndef APP_H
#define APP_H

#include <stddef.h>
#include <stdint.h>

constexpr size_t RX_BUF_SIZE = 16;
constexpr uint32_t TIMER_FLAG_PERIOD = 5;

extern volatile uint8_t uart_hw_dr;

void app_init(void);
void timer_isr(void);
void uart_isr(void);

uint64_t app_ticks(void);
bool app_take_timer_flag(void);
bool app_read_byte(uint8_t *out);
size_t app_rx_count(void);
uint32_t app_rx_overflows(void);

#endif
