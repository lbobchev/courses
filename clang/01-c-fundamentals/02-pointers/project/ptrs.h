#ifndef PTRS_H
#define PTRS_H

#include <stddef.h>

void swap_ints(int *a, int *b);
[[nodiscard]] const int *find_max(const int *begin, const int *end);
void str_reverse(char *s);
[[nodiscard]] char **str_split(const char *s, char delim, size_t *count);
void str_split_free(char **tokens, size_t count);

#endif
