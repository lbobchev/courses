#include <stdio.h>
#include <unistd.h>

void win(void)
{
    printf("You win! Control flow hijacked.\n");
}

static void vulnerable(void)
{
    char buf[64];
    ssize_t n;

    printf("Enter some text: ");
    n = read(0, buf, sizeof buf - 1);
    if (n < 0)
        n = 0;
    buf[n] = '\0';
    printf("You entered: %s\n", buf);
}

int main(void)
{
    setbuf(stdout, nullptr);
    vulnerable();
    return 0;
}
