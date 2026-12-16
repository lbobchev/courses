#include "uart.h"

#include <inttypes.h>
#include <stdio.h>

int main(void)
{
    static uart_regs fake;

    uart_init(&fake, 16);
    printf("CR after init: 0x%08" PRIX32 "\n", fake.cr);

    fake.sr |= UART_SR_TX_READY;
    size_t sent = uart_puts(&fake, "Hi");
    printf("sent %zu bytes, last on DR: %c\n", sent, (char)fake.dr);

    fake.sr |= UART_SR_RX_READY;
    fake.dr = 'A';
    char c = 0;
    if (uart_getchar(&fake, &c))
        printf("RX byte: %c\n", c);
    return 0;
}
