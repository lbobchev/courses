#include "safe_input.h"

#include <stdio.h>
#include <unistd.h>

// TODO(6): read at most size - 1 bytes, add the terminator, return the count. Return -1 for a null buffer, size 0, or a read error.
ssize_t read_input(int fd, char *buf, size_t size)
{
    (void)fd;
    (void)buf;
    (void)size;
    return -1;
}

// TODO(7): write "Input: " followed by input with snprintf. Return 0 on success, -1 if it does not fit or an argument is invalid.
int format_input(char *buf, size_t size, const char *input)
{
    (void)buf;
    (void)size;
    (void)input;
    return -1;
}
