#include <stdio.h>

void win(void)
{
    printf("You Win! Format string exploit successful.\n");
}

int can_win = 0;

int main(void)
{
    char buf[256];

    setbuf(stdout, nullptr);

    printf("Enter your input: ");
    if (fgets(buf, sizeof buf, stdin) == nullptr)
        return 1;

    printf(buf);
    printf("\n");

    if (can_win)
        win();
    else
        printf("can_win is still 0\n");

    return 0;
}
