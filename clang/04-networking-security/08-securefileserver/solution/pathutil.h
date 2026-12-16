#ifndef PATHUTIL_H
#define PATHUTIL_H

#include <stdbool.h>
#include <stddef.h>

int url_decode(const char *in, char *out, size_t out_size);
bool openat2_available(void);
int open_beneath(int dirfd, const char *rel, bool allow_openat2);

#endif
