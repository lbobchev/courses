#include "chat.h"

#include <limits.h>
#include <poll.h>
#include <stdio.h>
#include <string.h>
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
    // TODO(8): loop for ever. Each round:
    //   fill a struct pollfd array: slot 0 is listen_fd (POLLIN), slot i + 1 is client i
    //   (POLLIN, plus POLLOUT when out_len > 0);
    //   call poll(fds, count + 1, -1), on EINTR try again;
    //   for each client that existed before this round: use revents for chat_on_writable / chat_on_readable
    //   (treat POLLHUP and POLLERR like POLLIN); if slot 0 is readable: chat_accept(&room, listen_fd, INT_MAX);
    //   at the end call room_sweep(&room).
    (void)room;
    return 1;
}
