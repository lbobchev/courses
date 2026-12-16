#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static char *make_label(int id)
{
    char *label = malloc(32);
    if (label != nullptr) {
        snprintf(label, 32, "item-%d", id);
    }
    return label;
}

int main(void)
{
    for (int i = 0; i < 3; i++) {
        char *label = make_label(i);
        printf("%s\n", label);
    }
    return 0;
}
