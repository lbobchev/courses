#include "chat.h"

#include <errno.h>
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

    int ep = epoll_create1(EPOLL_CLOEXEC);
    if (ep < 0) {
        perror("epoll_create1");
        return 1;
    }
    struct epoll_event lev = { .events = EPOLLIN, .data.ptr = nullptr };
    if (epoll_ctl(ep, EPOLL_CTL_ADD, listen_fd, &lev) < 0) {
        perror("epoll_ctl");
        return 1;
    }

    chat_room room;
    room_init(&room);
    struct epoll_event events[MAX_EVENTS];
    for (;;) {
        int n = epoll_wait(ep, events, MAX_EVENTS, -1);
        if (n < 0) {
            if (errno != EINTR)
                perror("epoll_wait");
            continue;
        }
        for (int i = 0; i < n; i++) {
            client *c = events[i].data.ptr;
            if (!c) {
                client *fresh = chat_accept(&room, listen_fd, INT_MAX);
                if (fresh) {
                    struct epoll_event ev = { .events = EPOLLIN, .data.ptr = fresh };
                    if (epoll_ctl(ep, EPOLL_CTL_ADD, fresh->fd, &ev) < 0)
                        fresh->dead = true;
                }
                continue;
            }
            if (c->dead)
                continue;
            if (events[i].events & EPOLLOUT)
                chat_on_writable(c);
            if (!c->dead && (events[i].events & (EPOLLIN | EPOLLHUP | EPOLLERR)))
                chat_on_readable(&room, c);
        }
        for (size_t i = 0; i < room.count; i++)
            sync_interest(ep, room.clients[i]);
        room_sweep(&room);
    }
}
