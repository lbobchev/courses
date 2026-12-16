#include "chat.h"

#include <errno.h>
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
    for (;;) {
        fd_set rfds, wfds;
        FD_ZERO(&rfds);
        FD_ZERO(&wfds);
        FD_SET(listen_fd, &rfds);
        int maxfd = listen_fd;
        for (size_t i = 0; i < room.count; i++) {
            const client *c = room.clients[i];
            FD_SET(c->fd, &rfds);
            if (c->out_len > 0)
                FD_SET(c->fd, &wfds);
            if (c->fd > maxfd)
                maxfd = c->fd;
        }
        if (select(maxfd + 1, &rfds, &wfds, nullptr, nullptr) < 0) {
            if (errno != EINTR)
                perror("select");
            continue;
        }
        size_t n = room.count;
        for (size_t i = 0; i < n; i++) {
            client *c = room.clients[i];
            if (!c->dead && FD_ISSET(c->fd, &wfds))
                chat_on_writable(c);
            if (!c->dead && FD_ISSET(c->fd, &rfds))
                chat_on_readable(&room, c);
        }
        if (FD_ISSET(listen_fd, &rfds))
            chat_accept(&room, listen_fd, FD_SETSIZE);
        room_sweep(&room);
    }
}
