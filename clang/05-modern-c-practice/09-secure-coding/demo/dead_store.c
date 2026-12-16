#include <string.h>

void use(const char *p);

void with_memset(void)
{
    char key[32];
    strcpy(key, "secret-key-material");
    use(key);
    memset(key, 0, sizeof key);
}

void with_volatile_wipe(void)
{
    char key[32];
    strcpy(key, "secret-key-material");
    use(key);
    volatile unsigned char *v = (volatile unsigned char *)key;
    for (size_t i = 0; i < sizeof key; i++) {
        v[i] = 0;
    }
}
