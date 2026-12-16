#include "chat.h"

#include <errno.h>
#include <fcntl.h>
#include <netdb.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <unistd.h>

static int resolve(const char *host, const char *port, int family, struct addrinfo **res)
{
    struct addrinfo hints = { .ai_family = family, .ai_socktype = SOCK_STREAM,
                              .ai_flags = AI_PASSIVE };
    return getaddrinfo(host, port, &hints, res);
}

int chat_listen(const char *host, const char *port)
{
    struct addrinfo *res = nullptr;
    int rc = resolve(host, port, host ? AF_UNSPEC : AF_INET6, &res);
    if (rc != 0 && !host)
        rc = resolve(host, port, AF_INET, &res);
    if (rc != 0) {
        fprintf(stderr, "getaddrinfo: %s\n", gai_strerror(rc));
        errno = EINVAL;
        return -1;
    }
    int fd = -1;
    int saved = 0;
    for (const struct addrinfo *ai = res; ai; ai = ai->ai_next) {
        fd = socket(ai->ai_family, ai->ai_socktype | SOCK_CLOEXEC, ai->ai_protocol);
        if (fd < 0) {
            saved = errno;
            continue;
        }
        int on = 1;
        setsockopt(fd, SOL_SOCKET, SO_REUSEADDR, &on, sizeof on);
        if (ai->ai_family == AF_INET6) {
            int off = 0;
            setsockopt(fd, IPPROTO_IPV6, IPV6_V6ONLY, &off, sizeof off);
        }
        if (bind(fd, ai->ai_addr, ai->ai_addrlen) == 0 && listen(fd, 511) == 0)
            break;
        saved = errno;
        close(fd);
        fd = -1;
    }
    freeaddrinfo(res);
    if (fd < 0)
        errno = saved;
    return fd;
}

uint16_t chat_port(int fd)
{
    struct sockaddr_storage ss;
    socklen_t len = sizeof ss;
    if (getsockname(fd, (struct sockaddr *)&ss, &len) < 0)
        return 0;
    if (ss.ss_family == AF_INET6)
        return ntohs(((struct sockaddr_in6 *)&ss)->sin6_port);
    if (ss.ss_family == AF_INET)
        return ntohs(((struct sockaddr_in *)&ss)->sin_port);
    return 0;
}

int chat_set_nonblocking(int fd)
{
    int flags = fcntl(fd, F_GETFL);
    if (flags < 0)
        return -1;
    return fcntl(fd, F_SETFL, flags | O_NONBLOCK);
}

client *client_new(int fd, unsigned id)
{
    client *c = calloc(1, sizeof *c);
    if (!c)
        return nullptr;
    c->fd = fd;
    c->id = id;
    return c;
}

void client_free(client *c)
{
    if (!c)
        return;
    if (c->fd >= 0)
        close(c->fd);
    free(c->out);
    free(c);
}

ssize_t chat_next_line(client *c, char *line, size_t size)
{
    (void)c;
    (void)line;
    (void)size;
    // TODO(1): find '\n' in c->in. Copy the line (without '\n' and without a '\r' before it) to line and add a NUL.
    // Remove the used bytes from c->in (memmove) and return the line length (0 for an empty line).
    // No '\n' yet: return CHAT_NO_LINE, or CHAT_LINE_TOO_LONG if c->in is full.
    return CHAT_NO_LINE;
}

ssize_t chat_read(client *c)
{
    (void)c;
    // TODO(2): recv() into the free part of c->in. Retry on EINTR. Return the byte count, 0 at end of file,
    // CHAT_WOULD_BLOCK for EAGAIN, -1 for any other error or when c->in is already full.
    return -1;
}

int chat_queue(client *c, const char *data, size_t len)
{
    (void)c;
    (void)data;
    (void)len;
    // TODO(3): append data to c->out. Grow c->out with realloc (update out_cap).
    // If out_len + len would pass CHAT_OUT_MAX, change nothing and return -1. Return 0 on success.
    return -1;
}

ssize_t chat_flush(client *c)
{
    (void)c;
    // TODO(4): send() from c->out with MSG_NOSIGNAL until it is empty or send() says EAGAIN. Retry on EINTR.
    // Remove the sent bytes from c->out. Return the bytes still queued, or -1 on a real error.
    return -1;
}

void room_init(chat_room *room)
{
    *room = (chat_room){ .next_id = 1 };
}

bool room_add(chat_room *room, client *c)
{
    if (room->count >= CHAT_MAX_CLIENTS)
        return false;
    room->clients[room->count++] = c;
    return true;
}

static void send_to(client *c, const char *text, size_t len)
{
    if (c->dead)
        return;
    if (chat_queue(c, text, len) < 0 || chat_flush(c) < 0)
        c->dead = true;
}

client *chat_accept(chat_room *room, int listen_fd, int max_fd)
{
    int fd = accept4(listen_fd, nullptr, nullptr, SOCK_NONBLOCK | SOCK_CLOEXEC);
    if (fd < 0)
        return nullptr;
    client *c = fd < max_fd && room->count < CHAT_MAX_CLIENTS
                    ? client_new(fd, room->next_id)
                    : nullptr;
    if (!c) {
        close(fd);
        return nullptr;
    }
    room->next_id++;
    room_add(room, c);
    char msg[32];
    int n = snprintf(msg, sizeof msg, "welcome %u\n", c->id);
    send_to(c, msg, (size_t)n);
    return c;
}

void room_broadcast(chat_room *room, const client *from, const char *line, size_t len)
{
    char msg[CHAT_LINE_MAX + 32];
    int n = snprintf(msg, sizeof msg, "%u: %.*s\n", from->id, (int)len, line);
    for (size_t i = 0; i < room->count; i++)
        if (room->clients[i] != from)
            send_to(room->clients[i], msg, (size_t)n);
}

void chat_on_readable(chat_room *room, client *c)
{
    ssize_t n = chat_read(c);
    if (n == CHAT_WOULD_BLOCK)
        return;
    if (n <= 0) {
        c->dead = true;
        return;
    }
    char line[CHAT_LINE_MAX + 1];
    ssize_t len;
    while ((len = chat_next_line(c, line, sizeof line)) >= 0)
        if (len > 0)
            room_broadcast(room, c, line, (size_t)len);
    if (len == CHAT_LINE_TOO_LONG)
        c->dead = true;
}

void chat_on_writable(client *c)
{
    if (chat_flush(c) < 0)
        c->dead = true;
}

size_t room_sweep(chat_room *room)
{
    size_t kept = 0;
    size_t removed = 0;
    for (size_t i = 0; i < room->count; i++) {
        client *c = room->clients[i];
        if (c->dead) {
            client_free(c);
            removed++;
        } else {
            room->clients[kept++] = c;
        }
    }
    room->count = kept;
    return removed;
}

void chat_echo_session(int fd)
{
    client *c = client_new(fd, 0);
    if (!c) {
        close(fd);
        return;
    }
    char line[CHAT_LINE_MAX + 1];
    for (;;) {
        ssize_t n = chat_read(c);
        if (n <= 0)
            break;
        ssize_t len;
        bool ok = true;
        while (ok && (len = chat_next_line(c, line, sizeof line)) >= 0) {
            if (len == 0)
                continue;
            char reply[CHAT_LINE_MAX + 16];
            int rl = snprintf(reply, sizeof reply, "echo: %s\n", line);
            ok = chat_queue(c, reply, (size_t)rl) == 0 && chat_flush(c) == 0;
        }
        if (!ok || chat_next_line(c, line, sizeof line) == CHAT_LINE_TOO_LONG)
            break;
    }
    client_free(c);
}
