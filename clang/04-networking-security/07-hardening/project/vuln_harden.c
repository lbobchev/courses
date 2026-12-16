#include <stdio.h>
#include <string.h>

static void vulnerable_read(void)
{
    char buf[64];
    if (scanf("%s", buf) != 1)
        return;
    printf("you typed: %s\n", buf);
}

static void vulnerable_sprintf(const char *input)
{
    char buf[64];
    sprintf(buf, "Input: %s", input);
    printf("%s\n", buf);
}

int main(int argc, char *argv[])
{
    setbuf(stdout, nullptr);
    if (argc >= 2 && strcmp(argv[1], "read") == 0) {
        vulnerable_read();
        return 0;
    }
    if (argc >= 3 && strcmp(argv[1], "fmt") == 0) {
        vulnerable_sprintf(argv[2]);
        return 0;
    }
    fprintf(stderr, "usage: %s read | fmt TEXT\n", argv[0]);
    return 2;
}
