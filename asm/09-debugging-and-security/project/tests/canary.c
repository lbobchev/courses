#include <string.h>

int fill(const char *s)
{
    char buf[32];
    strcpy(buf, s);
    return buf[0];
}

int main(int argc, char **argv)
{
    return argc > 1 ? fill(argv[1]) : 0;
}
