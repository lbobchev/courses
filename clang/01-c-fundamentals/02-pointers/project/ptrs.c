#include "ptrs.h"

#include <stdlib.h>
#include <string.h>

/* TODO(1): Swap the two ints that a and b point to. */
void swap_ints(int *a, int *b)
{
    (void)a;
    (void)b;
}

/* TODO(2): Return a pointer to the largest element of the range [begin, end).
 * Return nullptr for an empty range. On a tie, return the first one.
 * Walk the range with a pointer. Do not use an index. */
const int *find_max(const int *begin, const int *end)
{
    (void)begin;
    (void)end;
    return nullptr;
}

/* TODO(3): Reverse the string in place. Use pointers only, no s[i].
 * Accept nullptr and the empty string. "hello" becomes "olleh". */
void str_reverse(char *s)
{
    (void)s;
}

/* TODO(4): Split s at each delim. Return a heap array of *count heap strings.
 * "a,b,c" gives 3 tokens. "a,,b" gives "a", "", "b". "" gives one empty token.
 * On bad arguments or failed allocation: set *count to 0 and return nullptr.
 * If an allocation fails halfway, free what you made first. */
char **str_split(const char *s, char delim, size_t *count)
{
    (void)s;
    (void)delim;
    if (count != nullptr) {
        *count = 0;
    }
    return nullptr;
}

/* TODO(5): Free every token and then the array. Accept nullptr. */
void str_split_free(char **tokens, size_t count)
{
    (void)tokens;
    (void)count;
}
