#include "net.h"

#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

int main(int argc, char *argv[])
{
    if (argc != 4) {
        fprintf(stderr, "usage: %s <host> <port> <message>\n", argv[0]);
        return 2;
    }
    int fd = net_connect(argv[1], argv[2]);
    if (fd < 0) {
        perror("connect");
        return 1;
    }

    size_t len = strlen(argv[3]);
    char *out = malloc(len + 1);
    if (!out) {
        close(fd);
        return 1;
    }
    ssize_t got = net_echo_exchange(fd, argv[3], len, out);
    close(fd);
    if (got < 0 || (size_t)got != len) {
        fprintf(stderr, "short echo: %zd of %zu bytes\n", got, len);
        free(out);
        return 1;
    }
    out[len] = '\0';
    printf("Echo: %s\n", out);
    free(out);
    return 0;
}
