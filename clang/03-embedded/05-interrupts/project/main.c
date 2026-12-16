#include "app.h"
#include "irqsim.h"

#include <inttypes.h>
#include <stdio.h>

int main(void)
{
    app_init();

    for (int i = 0; i < 12; i++) {
        irq_advance(1);
        irq_trigger(IRQ_TIMER);
        if (i % 4 == 0) {
            uart_hw_dr = (uint8_t)('A' + i);
            irq_trigger(IRQ_UART);
        }
        if (app_take_timer_flag())
            printf("tick %" PRIu64 ": timer flag\n", app_ticks());
    }

    uint8_t b;
    while (app_read_byte(&b))
        printf("rx: %c\n", b);
    printf("timer runs: %" PRIu32 ", uart runs: %" PRIu32 "\n",
           irq_run_count(IRQ_TIMER), irq_run_count(IRQ_UART));
    return 0;
}
