#include <stdint.h>

int g_init = 42;
int g_zero;
int g_array[4] = { 1, 2, 3, 4 };
int g_bss_array[64];
const int g_const = 100;

static unsigned check(void)
{
    unsigned bad = 0;
    if (g_init != 42 || g_array[0] != 1 || g_array[3] != 4)
        bad |= 1u;
    if (g_zero != 0)
        bad |= 2u;
    for (unsigned i = 0; i < 64; i++)
        if (g_bss_array[i] != 0)
            bad |= 2u;
    if (g_const != 100)
        bad |= 4u;
    return bad;
}

#if defined(__arm__)
static void uart_puts(const char *s)
{
    volatile uint32_t *dr = (volatile uint32_t *)0x4000C000u;
    while (*s)
        *dr = (uint8_t)*s++;
}
#endif

[[noreturn]] void app_main(void)
{
    unsigned bad = check();
#if defined(HOST_SIM) && defined(__x86_64__)
    long code = bad;
    __asm__ volatile ("syscall" : : "a"(231), "D"(code) : "rcx", "r11", "memory");
#elif defined(__arm__)
    uart_puts(bad == 0 ? "OK\n" : "FAIL\n");
#else
    (void)bad;
#endif
    for (;;) { }
}
