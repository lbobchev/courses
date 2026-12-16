#include "ptrs.h"

#include <stdio.h>

int main(void)
{
    char word[] = "hello";
    str_reverse(word);
    printf("Reversed: %s\n", word);

    int values[] = {3, 9, 4, 9, 1};
    const int *max = find_max(values, values + 5);
    if (max != nullptr) {
        printf("Largest: %d at index %td\n", *max, max - values);
    }

    size_t count = 0;
    char **tokens = str_split("apple,banana,cherry", ',', &count);
    for (size_t i = 0; i < count; i++) {
        printf("Token %zu: %s\n", i, tokens[i]);
    }
    str_split_free(tokens, count);
    return 0;
}
