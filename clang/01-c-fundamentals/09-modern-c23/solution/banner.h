#ifndef BANNER_H
#define BANNER_H

#include <stdbool.h>
#include <stddef.h>

const unsigned char *banner_data(size_t *length);
bool banner_is_embedded(void);

#endif
