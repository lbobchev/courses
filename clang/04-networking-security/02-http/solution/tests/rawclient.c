#include <errno.h>
#include <netdb.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <time.h>
#include <unistd.h>

static int dial(const char *host, const char *port)
{
    struct addrinfo hints = { .ai_family = AF_UNSPEC, .ai_socktype = SOCK_STREAM };
    struct addrinfo *res = nullptr;
    if (getaddrinfo(host, port, &hints, &res) != 0)
        return -1;
    int fd = -1;
    for (const struct addrinfo *ai = res; ai; ai = ai->ai_next) {
        fd = socket(ai->ai_family, ai->ai_socktype, ai->ai_protocol);
        if (fd < 0)
            continue;
        if (connect(fd, ai->ai_addr, ai->ai_addrlen) == 0)
            break;
        close(fd);
        fd = -1;
    }
    freeaddrinfo(res);
    return fd;
}

int main(int argc, char *argv[])
{
    bool body_only = false;
    size_t split = 0;
    int i = 1;
    for (; i < argc && argv[i][0] == '-' && argv[i][1] != '\0'; i++) {
        if (strcmp(argv[i], "-b") == 0)
            body_only = true;
        else if (strcmp(argv[i], "-s") == 0 && i + 1 < argc)
            split = (size_t)atoi(argv[++i]);
        else
            break;
    }
    if (argc - i != 2) {
        fprintf(stderr, "usage: %s [-b] [-s N] host port < request\n", argv[0]);
        return 2;
    }

    size_t cap = 1 << 16;
    size_t len = 0;
    char *req = malloc(cap);
    for (;;) {
        if (len == cap) {
            cap *= 2;
            req = realloc(req, cap);
        }
        ssize_t n = read(0, req + len, cap - len);
        if (n <= 0)
            break;
        len += (size_t)n;
    }

    int fd = dial(argv[i], argv[i + 1]);
    if (fd < 0) {
        perror("connect");
        return 1;
    }
    size_t step = split ? split : len;
    for (size_t off = 0; off < len; off += step) {
        size_t n = len - off < step ? len - off : step;
        if (send(fd, req + off, n, MSG_NOSIGNAL) < 0)
            break;
        if (split) {
            struct timespec ts = { .tv_nsec = 40 * 1000 * 1000 };
            nanosleep(&ts, nullptr);
        }
    }

    size_t rcap = 1 << 16;
    size_t rlen = 0;
    char *resp = malloc(rcap);
    for (;;) {
        if (rlen == rcap) {
            rcap *= 2;
            resp = realloc(resp, rcap);
        }
        ssize_t n = recv(fd, resp + rlen, rcap - rlen, 0);
        if (n <= 0)
            break;
        rlen += (size_t)n;
    }
    close(fd);

    size_t start = 0;
    if (body_only) {
        for (size_t k = 0; k + 3 < rlen; k++) {
            if (memcmp(resp + k, "\r\n\r\n", 4) == 0) {
                start = k + 4;
                break;
            }
        }
    }
    fwrite(resp + start, 1, rlen - start, stdout);
    free(req);
    free(resp);
    return 0;
}
