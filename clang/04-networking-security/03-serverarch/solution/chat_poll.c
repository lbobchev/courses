#include "chat.h"

#include <errno.h>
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
    struct pollfd fds[CHAT_MAX_CLIENTS + 1];
    for (;;) {
        size_t n = room.count;
        fds[0] = (struct pollfd){ .fd = listen_fd, .events = POLLIN };
        for (size_t i = 0; i < n; i++) {
            const client *c = room.clients[i];
            fds[i + 1] = (struct pollfd){ .fd = c->fd,
                                          .events = (short)(POLLIN | (c->out_len > 0 ? POLLOUT : 0)) };
        }
        if (poll(fds, (nfds_t)(n + 1), -1) < 0) {
            if (errno != EINTR)
                perror("poll");
            continue;
        }
        for (size_t i = 0; i < n; i++) {
            client *c = room.clients[i];
            short re = fds[i + 1].revents;
            if (!c->dead && (re & POLLOUT))
                chat_on_writable(c);
            if (!c->dead && (re & (POLLIN | POLLHUP | POLLERR)))
                chat_on_readable(&room, c);
        }
        if (fds[0].revents & POLLIN)
            chat_accept(&room, listen_fd, INT_MAX);
        room_sweep(&room);
    }
}
