#include <stdio.h>
#include <stdlib.h>
#include <string.h>

int main(void)
{
    char *name = malloc(16);
    if (name == nullptr) {
        return 1;
    }
    strcpy(name, "alice");
    free(name);
    printf("name is %s\n", name);
    return 0;
}
