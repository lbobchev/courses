#include "chat.h"

#include <limits.h>
#include <stdio.h>
#include <string.h>
#include <sys/epoll.h>
#include <unistd.h>

constexpr int MAX_EVENTS = 64;

static void sync_interest(int ep, client *c)
{
    bool want = c->out_len > 0;
    if (c->dead || want == c->want_write)
        return;
    struct epoll_event ev = { .events = EPOLLIN | (want ? EPOLLOUT : 0u), .data.ptr = c };
    if (epoll_ctl(ep, EPOLL_CTL_MOD, c->fd, &ev) == 0)
        c->want_write = want;
}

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
    // TODO(9): epoll_create1(EPOLL_CLOEXEC). Add listen_fd with EPOLLIN and data.ptr = nullptr.
    // Loop for ever: epoll_wait() into events[MAX_EVENTS], on EINTR try again. For each event:
    //   data.ptr == nullptr: chat_accept(&room, listen_fd, INT_MAX), add the new client with EPOLLIN, data.ptr = client;
    //   else: skip a dead client, EPOLLOUT -> chat_on_writable, EPOLLIN/EPOLLHUP/EPOLLERR -> chat_on_readable.
    // After the batch: sync_interest(ep, c) for every client, then room_sweep(&room) (never free a client inside the batch).
    (void)room;
    (void)sync_interest;
    (void)MAX_EVENTS;
    return 1;
}
