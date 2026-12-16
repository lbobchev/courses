#ifndef SAFE_INPUT_H
#define SAFE_INPUT_H

#include <stddef.h>
#include <sys/types.h>

ssize_t read_input(int fd, char *buf, size_t size);
int format_input(char *buf, size_t size, const char *input);

#endif
