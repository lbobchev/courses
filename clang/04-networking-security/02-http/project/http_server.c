#include "net.h"
#include "server.h"

#include <errno.h>
#include <stdio.h>
#include <string.h>
#include <sys/socket.h>
#include <unistd.h>

int main(int argc, char *argv[])
{
    if (argc != 4) {
        fprintf(stderr, "usage: %s <root-dir> <host|-> <port>\n", argv[0]);
        return 2;
    }
    const char *host = strcmp(argv[2], "-") == 0 ? nullptr : argv[2];

    int listen_fd = net_listen(host, argv[3], 16);
    if (listen_fd < 0) {
        perror("listen");
        return 1;
    }
    printf("listening on port %u, serving %s\n", net_local_port(listen_fd), argv[1]);
    fflush(stdout);

    for (;;) {
        int fd = accept(listen_fd, nullptr, nullptr);
        if (fd < 0) {
            if (errno != EINTR)
                perror("accept");
            continue;
        }
        (void)http_serve_connection(fd, argv[1]);
        close(fd);
    }
}
