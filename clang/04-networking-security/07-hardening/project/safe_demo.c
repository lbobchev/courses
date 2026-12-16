#include "safe_input.h"

#include <stdio.h>
#include <unistd.h>

int main(void)
{
    char buf[64];
    ssize_t n = read_input(STDIN_FILENO, buf, sizeof buf);
    if (n < 0) {
        fputs("read error\n", stderr);
        return 1;
    }
    printf("read %zd bytes\n", n);
    return 0;
}
