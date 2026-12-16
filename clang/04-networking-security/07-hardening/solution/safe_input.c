#include "safe_input.h"

#include <stdio.h>
#include <unistd.h>

ssize_t read_input(int fd, char *buf, size_t size)
{
    if (!buf || size == 0)
        return -1;
    ssize_t n = read(fd, buf, size - 1);
    if (n < 0)
        return -1;
    buf[n] = '\0';
    return n;
}

int format_input(char *buf, size_t size, const char *input)
{
    if (!buf || size == 0 || !input)
        return -1;
    int n = snprintf(buf, size, "Input: %s", input);
    return n >= 0 && (size_t)n < size ? 0 : -1;
}
