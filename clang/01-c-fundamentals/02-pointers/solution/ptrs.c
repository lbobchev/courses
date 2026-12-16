#include "ptrs.h"

#include <stdlib.h>
#include <string.h>

void swap_ints(int *a, int *b)
{
    int tmp = *a;
    *a = *b;
    *b = tmp;
}

const int *find_max(const int *begin, const int *end)
{
    if (begin == end) {
        return nullptr;
    }
    const int *best = begin;
    for (const int *p = begin + 1; p != end; p++) {
        if (*p > *best) {
            best = p;
        }
    }
    return best;
}

void str_reverse(char *s)
{
    if (s == nullptr) {
        return;
    }
    char *end = s;
    while (*end != '\0') {
        end++;
    }
    if (end == s) {
        return;
    }
    end--;
    while (s < end) {
        char tmp = *s;
        *s++ = *end;
        *end-- = tmp;
    }
}

char **str_split(const char *s, char delim, size_t *count)
{
    if (count == nullptr) {
        return nullptr;
    }
    *count = 0;
    if (s == nullptr) {
        return nullptr;
    }

    size_t n = 1;
    for (const char *p = s; *p != '\0'; p++) {
        if (*p == delim) {
            n++;
        }
    }

    char **tokens = calloc(n, sizeof *tokens);
    if (tokens == nullptr) {
        return nullptr;
    }

    const char *start = s;
    for (size_t i = 0; i < n; i++) {
        const char *end = start;
        while (*end != '\0' && *end != delim) {
            end++;
        }
        size_t len = (size_t)(end - start);
        tokens[i] = malloc(len + 1);
        if (tokens[i] == nullptr) {
            str_split_free(tokens, n);
            return nullptr;
        }
        memcpy(tokens[i], start, len);
        tokens[i][len] = '\0';
        if (*end == delim) {
            start = end + 1;
        }
    }

    *count = n;
    return tokens;
}

void str_split_free(char **tokens, size_t count)
{
    if (tokens == nullptr) {
        return;
    }
    for (size_t i = 0; i < count; i++) {
        free(tokens[i]);
    }
    free(tokens);
}
