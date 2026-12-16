#ifndef PARSE_H
#define PARSE_H

#include <stddef.h>

int parse_sample_line(const char *line, int *channel, int *value);
int format_sample_line(char *buf, size_t cap, int channel, int value);

#endif
