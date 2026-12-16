#include "net.h"

#include <errno.h>
#include <stdio.h>
#include <string.h>
#include <sys/socket.h>
#include <unistd.h>

int main(int argc, char *argv[])
{
    if (argc != 3) {
        fprintf(stderr, "usage: %s <host|-> <port>\n", argv[0]);
        return 2;
    }
    const char *host = strcmp(argv[1], "-") == 0 ? nullptr : argv[1];

    int listen_fd = net_listen(host, argv[2], 16);
    if (listen_fd < 0) {
        perror("listen");
        return 1;
    }
    printf("listening on port %u\n", net_local_port(listen_fd));
    fflush(stdout);

    for (;;) {
        int client_fd = accept(listen_fd, nullptr, nullptr);
        if (client_fd < 0) {
            if (errno == EINTR)
                continue;
            perror("accept");
            continue;
        }
        char peer[128] = "?";
        (void)net_peer_name(client_fd, peer, sizeof peer);
        printf("connection from %s\n", peer);
        fflush(stdout);
        if (net_serve_echo(client_fd) < 0)
            perror("echo");
        printf("closed %s\n", peer);
        fflush(stdout);
        close(client_fd);
    }
}
