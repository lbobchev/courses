#include <stdint.h>

extern uint32_t _sdata, _edata, _sidata;
extern uint32_t _sbss, _ebss;
extern char _estack;

[[noreturn]] void app_main(void);

[[noreturn, gnu::used]] void _start(void)
{
    const uint32_t *src = &_sidata;
    for (uint32_t *dst = &_sdata; dst < &_edata;)
        *dst++ = *src++;
    for (uint32_t *dst = &_sbss; dst < &_ebss;)
        *dst++ = 0;
    app_main();
}

[[gnu::section(".vectors"), gnu::used]]
const uintptr_t vectors[2] = { (uintptr_t)&_estack, (uintptr_t)_start };
