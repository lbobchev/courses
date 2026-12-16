#include "../uart.h"

#include <stdio.h>

static int passed;
static int failed;

#define CHECK(cond)                                                    \
    do {                                                               \
        if (cond) {                                                    \
            passed++;                                                  \
        } else {                                                       \
            failed++;                                                  \
            printf("FAIL %s:%d: %s\n", __FILE__, __LINE__, #cond);     \
        }                                                              \
    } while (0)

static uart_regs fake;

static void reset(void)
{
    fake.dr = 0;
    fake.sr = 0;
    fake.cr = 0;
}

static void test_layout(void)
{
    CHECK(sizeof(uart_regs) == 12);
    CHECK(offsetof(uart_regs, dr) == 0);
    CHECK(offsetof(uart_regs, sr) == 4);
    CHECK(offsetof(uart_regs, cr) == 8);
    CHECK(_Generic(&fake.dr, volatile uint32_t *: true, default: false));
    CHECK(_Generic(&fake.sr, volatile uint32_t *: true, default: false));
    CHECK(_Generic(&fake.cr, volatile uint32_t *: true, default: false));
}

static void test_init(void)
{
    reset();
    fake.sr = 0x55;
    uart_init(&fake, 16);
    CHECK(fake.cr == 0x1003u);
    CHECK(fake.sr == 0x55u);
    uart_init(&fake, 0xFF);
    CHECK(fake.cr == 0xFF03u);
    uart_init(&fake, 0);
    CHECK(fake.cr == 0x0003u);
}

static void test_modify(void)
{
    uint32_t reg = 0xFFFFu;
    reg_modify(&reg, 0xFF00u, 0x1200u);
    CHECK(reg == 0x12FFu);
    reg_modify(&reg, 0x00F0u, 0xFFFFu);
    CHECK(reg == 0x12FFu);
    reg_modify(&reg, 0x000Fu, 0u);
    CHECK(reg == 0x12F0u);
}

static void test_set_baud(void)
{
    reset();
    fake.cr = UART_CR_TX_ENABLE | UART_CR_RX_ENABLE;
    uart_set_baud(&fake, 0x20);
    CHECK(fake.cr == 0x2003u);
    uart_set_baud(&fake, 0x05);
    CHECK(fake.cr == 0x0503u);
}

static void test_putchar(void)
{
    reset();
    CHECK(!uart_putchar(&fake, 'X'));
    CHECK(fake.dr == 0);
    fake.sr = UART_SR_TX_READY;
    CHECK(uart_putchar(&fake, 'H'));
    CHECK(fake.dr == 'H');
    CHECK(uart_putchar(&fake, (char)0xE9));
    CHECK(fake.dr == 0xE9u);
}

static void test_getchar(void)
{
    reset();
    char c = 'z';
    CHECK(!uart_getchar(&fake, &c));
    CHECK(c == 'z');
    fake.sr = UART_SR_RX_READY;
    fake.dr = 0x41;
    CHECK(uart_getchar(&fake, &c));
    CHECK(c == 'A');
    fake.dr = 0x1F42;
    CHECK(uart_getchar(&fake, &c));
    CHECK(c == 'B');
}

static void test_puts(void)
{
    reset();
    CHECK(uart_puts(&fake, "abc") == 0);
    fake.sr = UART_SR_TX_READY;
    CHECK(uart_puts(&fake, "abc") == 3);
    CHECK(fake.dr == 'c');
    CHECK(uart_puts(&fake, "") == 0);
}

int main(void)
{
    test_layout();
    test_init();
    test_modify();
    test_set_baud();
    test_putchar();
    test_getchar();
    test_puts();
    printf("%d passed, %d failed\n", passed, failed);
    return failed != 0;
}
