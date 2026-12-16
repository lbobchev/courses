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

    // TODO(7): loop for ever: accept() a client (retry on EINTR, report other errors and continue).
    // Print "connection from <peer>" (net_peer_name), call net_serve_echo(), print "closed <peer>",
    // close the client socket. Flush stdout after each line so that the tests can read the log.
    (void)errno;
    close(listen_fd);
    return 0;
}
