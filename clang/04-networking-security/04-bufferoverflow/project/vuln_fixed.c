#include <stdio.h>
#include <unistd.h>

void win(void)
{
    printf("You win! Control flow hijacked.\n");
}

static void vulnerable(void)
{
    char buf[64];

    // TODO(3): read at most sizeof buf - 1 bytes with read(), check for
    // a negative return, and NUL-terminate buf at the byte count you got.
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
