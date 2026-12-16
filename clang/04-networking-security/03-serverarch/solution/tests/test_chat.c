#include "../chat.h"

#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <unistd.h>

static int passed;
static int failed;

#define CHECK(cond)                                                    \
    do {                                                               \
        if (cond) {                                                    \
            passed++;                                                  \
        } else {                                                       \
            failed++;                                                  \
            printf("FAIL %s:%d: %s\n", __FILE__, __LINE__, #cond);     \
        }                                                              \
    } while (0)

static void pair(int sv[2])
{
    socketpair(AF_UNIX, SOCK_STREAM, 0, sv);
    chat_set_nonblocking(sv[0]);
    chat_set_nonblocking(sv[1]);
}

static void feed(client *c, const char *s)
{
    size_t n = strlen(s);
    memcpy(c->in + c->in_len, s, n);
    c->in_len += n;
}

static void test_next_line(void)
{
    client *c = client_new(-1, 1);
    char line[CHAT_LINE_MAX + 1];

    CHECK(chat_next_line(c, line, sizeof line) == CHAT_NO_LINE);
    feed(c, "hel");
    CHECK(chat_next_line(c, line, sizeof line) == CHAT_NO_LINE);
    CHECK(c->in_len == 3);
    feed(c, "lo\nwor");
    CHECK(chat_next_line(c, line, sizeof line) == 5);
    CHECK(strcmp(line, "hello") == 0);
    CHECK(c->in_len == 3);
    CHECK(memcmp(c->in, "wor", 3) == 0);
    CHECK(chat_next_line(c, line, sizeof line) == CHAT_NO_LINE);
    feed(c, "ld\r\n\nlast\n");
    CHECK(chat_next_line(c, line, sizeof line) == 5);
    CHECK(strcmp(line, "world") == 0);
    CHECK(chat_next_line(c, line, sizeof line) == 0);
    CHECK(strcmp(line, "") == 0);
    CHECK(chat_next_line(c, line, sizeof line) == 4);
    CHECK(strcmp(line, "last") == 0);
    CHECK(c->in_len == 0);
    client_free(c);

    c = client_new(-1, 2);
    memset(c->in, 'x', CHAT_LINE_MAX);
    c->in_len = CHAT_LINE_MAX;
    CHECK(chat_next_line(c, line, sizeof line) == CHAT_LINE_TOO_LONG);
    client_free(c);

    c = client_new(-1, 3);
    memset(c->in, 'y', CHAT_LINE_MAX - 1);
    c->in[CHAT_LINE_MAX - 1] = '\n';
    c->in_len = CHAT_LINE_MAX;
    CHECK(chat_next_line(c, line, sizeof line) == (ssize_t)CHAT_LINE_MAX - 1);
    CHECK(c->in_len == 0);
    client_free(c);
}

static void test_read(void)
{
    int sv[2];
    pair(sv);
    client *c = client_new(sv[0], 1);
    CHECK(chat_read(c) == CHAT_WOULD_BLOCK);
    CHECK(write(sv[1], "abc", 3) == 3);
    CHECK(chat_read(c) == 3);
    CHECK(c->in_len == 3);
    CHECK(memcmp(c->in, "abc", 3) == 0);
    CHECK(write(sv[1], "de", 2) == 2);
    CHECK(chat_read(c) == 2);
    CHECK(c->in_len == 5);
    CHECK(memcmp(c->in, "abcde", 5) == 0);
    close(sv[1]);
    CHECK(chat_read(c) == 0);
    client_free(c);

    pair(sv);
    c = client_new(sv[0], 2);
    char big[CHAT_LINE_MAX * 2];
    memset(big, 'z', sizeof big);
    CHECK(write(sv[1], big, sizeof big) == (ssize_t)sizeof big);
    CHECK(chat_read(c) == (ssize_t)CHAT_LINE_MAX);
    CHECK(c->in_len == CHAT_LINE_MAX);
    client_free(c);
    close(sv[1]);
}

static void test_queue(void)
{
    client *c = client_new(-1, 1);
    CHECK(chat_queue(c, "abc", 3) == 0);
    CHECK(chat_queue(c, "def", 3) == 0);
    CHECK(c->out_len == 6);
    CHECK(c->out && memcmp(c->out, "abcdef", 6) == 0);

    char *chunk = malloc(CHAT_OUT_MAX);
    memset(chunk, 'q', CHAT_OUT_MAX);
    CHECK(chat_queue(c, chunk, CHAT_OUT_MAX) == -1);
    CHECK(c->out_len == 6);
    CHECK(chat_queue(c, chunk, CHAT_OUT_MAX - 6) == 0);
    CHECK(c->out_len == CHAT_OUT_MAX);
    CHECK(chat_queue(c, "x", 1) == -1);
    CHECK(c->out_len == CHAT_OUT_MAX);
    free(chunk);
    client_free(c);
}

static void test_flush(void)
{
    int sv[2];
    pair(sv);
    client *c = client_new(sv[0], 1);
    CHECK(chat_flush(c) == 0);
    chat_queue(c, "hello", 5);
    CHECK(chat_flush(c) == 0);
    CHECK(c->out_len == 0);
    char buf[16];
    CHECK(read(sv[1], buf, sizeof buf) == 5);
    CHECK(memcmp(buf, "hello", 5) == 0);

    int small = 4096;
    setsockopt(sv[0], SOL_SOCKET, SO_SNDBUF, &small, sizeof small);
    char *data = malloc(CHAT_OUT_MAX);
    for (size_t i = 0; i < CHAT_OUT_MAX; i++)
        data[i] = (char)('a' + i % 26);
    CHECK(chat_queue(c, data, CHAT_OUT_MAX) == 0);
    ssize_t left = chat_flush(c);
    CHECK(left > 0);
    CHECK((size_t)left == c->out_len);

    char *got = malloc(CHAT_OUT_MAX);
    size_t total = 0;
    for (int round = 0; round < 1000 && total < CHAT_OUT_MAX; round++) {
        ssize_t r = read(sv[1], got + total, CHAT_OUT_MAX - total);
        if (r > 0)
            total += (size_t)r;
        if (chat_flush(c) < 0)
            break;
    }
    CHECK(c->out_len == 0);
    CHECK(total == CHAT_OUT_MAX);
    CHECK(memcmp(got, data, CHAT_OUT_MAX) == 0);
    free(got);
    free(data);

    close(sv[1]);
    chat_queue(c, "late", 4);
    CHECK(chat_flush(c) == -1);
    client_free(c);
}

static void test_room(void)
{
    chat_room room;
    room_init(&room);
    int sv[3][2];
    client *cl[3];
    for (int i = 0; i < 3; i++) {
        pair(sv[i]);
        cl[i] = client_new(sv[i][0], room.next_id++);
        CHECK(room_add(&room, cl[i]));
    }
    CHECK(room.count == 3);

    room_broadcast(&room, cl[0], "hi there", 8);
    char buf[64];
    ssize_t n = read(sv[1][1], buf, sizeof buf);
    CHECK(n == 12);
    CHECK(n == 12 && memcmp(buf, "1: hi there\n", 12) == 0);
    n = read(sv[2][1], buf, sizeof buf);
    CHECK(n == 12);
    CHECK(read(sv[0][1], buf, sizeof buf) < 0 && errno == EAGAIN);

    close(sv[1][1]);
    room_broadcast(&room, cl[0], "again", 5);
    CHECK(cl[1]->dead);
    CHECK(!cl[2]->dead);
    CHECK(read(sv[2][1], buf, sizeof buf) == 9);
    CHECK(room_sweep(&room) == 1);
    CHECK(room.count == 2);
    CHECK(room.clients[0] == cl[0]);
    CHECK(room.clients[1] == cl[2]);

    for (size_t i = 0; i < room.count; i++)
        client_free(room.clients[i]);
    close(sv[0][1]);
    close(sv[2][1]);
}

int main(void)
{
    test_next_line();
    test_read();
    test_queue();
    test_flush();
    test_room();
    printf("%d passed, %d failed\n", passed, failed);
    return failed != 0;
}
