#include <stdio.h>

void win(void)
{
    printf("You win! Control flow hijacked.\n");
}

static void vulnerable(void)
{
    char buf[64];

    printf("Enter some text: ");
    scanf("%s", buf);
    printf("You entered: %s\n", buf);
}

int main(void)
{
    setbuf(stdout, nullptr);
    vulnerable();
    return 0;
}
