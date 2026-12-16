#include <stdint.h>

extern uint32_t _sdata, _edata, _sidata;
extern uint32_t _sbss, _ebss;
extern char _estack;

[[noreturn]] void app_main(void);

[[noreturn, gnu::used]] void _start(void)
{
    // TODO(5): copy 32-bit words from _sidata (flash) to _sdata .. _edata (RAM).

    // TODO(6): write 0 to every 32-bit word from _sbss to _ebss.

    app_main();
}

// TODO(7): the first entry must be the initial stack pointer (&_estack), the second the reset handler (_start).
[[gnu::section(".vectors"), gnu::used]]
const uintptr_t vectors[2] = { 0, 0 };
