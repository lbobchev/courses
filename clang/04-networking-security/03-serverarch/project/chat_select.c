#include "chat.h"

#include <stdio.h>
#include <string.h>
#include <sys/select.h>
#include <unistd.h>

int main(int argc, char *argv[])
{
    if (argc != 3) {
        fprintf(stderr, "usage: %s <host|-> <port>\n", argv[0]);
        return 2;
    }
    const char *host = strcmp(argv[1], "-") == 0 ? nullptr : argv[1];

    int listen_fd = chat_listen(host, argv[2]);
    if (listen_fd < 0) {
        perror("listen");
        return 1;
    }
    chat_set_nonblocking(listen_fd);
    printf("listening on port %u\n", chat_port(listen_fd));
    fflush(stdout);

    chat_room room;
    room_init(&room);
    // TODO(7): loop for ever. Each round:
    //   build an fd_set for reading (listen_fd and every client) and one for writing (clients with out_len > 0);
    //   call select(maxfd + 1, ...), on EINTR try again;
    //   for each client that existed before this round: chat_on_writable / chat_on_readable if its fd is set
    //   and the client is not dead; if listen_fd is set: chat_accept(&room, listen_fd, FD_SETSIZE);
    //   at the end call room_sweep(&room).
    (void)room;
    return 1;
}
