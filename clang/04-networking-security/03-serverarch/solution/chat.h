#ifndef CHAT_H
#define CHAT_H

#include <stddef.h>
#include <stdint.h>
#include <sys/types.h>

constexpr size_t CHAT_LINE_MAX = 1024;
constexpr size_t CHAT_OUT_MAX = 65536;
constexpr size_t CHAT_MAX_CLIENTS = 1000;

constexpr ssize_t CHAT_NO_LINE = -1;
constexpr ssize_t CHAT_LINE_TOO_LONG = -2;
constexpr ssize_t CHAT_WOULD_BLOCK = -2;

typedef struct {
    int fd;
    unsigned id;
    char in[CHAT_LINE_MAX];
    size_t in_len;
    char *out;
    size_t out_len;
    size_t out_cap;
    bool dead;
    bool want_write;
} client;

typedef struct {
    client *clients[CHAT_MAX_CLIENTS];
    size_t count;
    unsigned next_id;
} chat_room;

int chat_listen(const char *host, const char *port);
uint16_t chat_port(int fd);
int chat_set_nonblocking(int fd);

client *client_new(int fd, unsigned id);
void client_free(client *c);

ssize_t chat_next_line(client *c, char *line, size_t size);
ssize_t chat_read(client *c);
int chat_queue(client *c, const char *data, size_t len);
ssize_t chat_flush(client *c);

void room_init(chat_room *room);
bool room_add(chat_room *room, client *c);
client *chat_accept(chat_room *room, int listen_fd, int max_fd);
void room_broadcast(chat_room *room, const client *from, const char *line, size_t len);
void chat_on_readable(chat_room *room, client *c);
void chat_on_writable(client *c);
size_t room_sweep(chat_room *room);

void chat_echo_session(int fd);

#endif
