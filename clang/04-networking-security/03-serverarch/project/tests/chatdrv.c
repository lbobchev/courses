#include <errno.h>
#include <netdb.h>
#include <poll.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <time.h>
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

constexpr int WAIT_MS = 3000;

typedef struct {
    int fd;
    char buf[1 << 16];
    size_t len;
    bool eof;
} conn;

static const char *g_host;
static const char *g_port;

static void sleep_ms(int ms)
{
    struct timespec ts = { .tv_sec = ms / 1000, .tv_nsec = (ms % 1000) * 1000000L };
    nanosleep(&ts, nullptr);
}

static conn *dial(void)
{
    struct addrinfo hints = { .ai_family = AF_UNSPEC, .ai_socktype = SOCK_STREAM };
    struct addrinfo *res = nullptr;
    if (getaddrinfo(g_host, g_port, &hints, &res) != 0)
        return nullptr;
    int fd = -1;
    for (const struct addrinfo *ai = res; ai; ai = ai->ai_next) {
        fd = socket(ai->ai_family, ai->ai_socktype, ai->ai_protocol);
        if (fd < 0)
            continue;
        if (connect(fd, ai->ai_addr, ai->ai_addrlen) == 0)
            break;
        close(fd);
        fd = -1;
    }
    freeaddrinfo(res);
    if (fd < 0)
        return nullptr;
    conn *c = calloc(1, sizeof *c);
    c->fd = fd;
    return c;
}

static void hang_up(conn *c)
{
    close(c->fd);
    free(c);
}

static void put(conn *c, const char *s)
{
    size_t n = strlen(s);
    size_t off = 0;
    while (off < n) {
        ssize_t w = send(c->fd, s + off, n - off, MSG_NOSIGNAL);
        if (w <= 0)
            return;
        off += (size_t)w;
    }
}

static bool fill(conn *c, int timeout_ms)
{
    struct pollfd p = { .fd = c->fd, .events = POLLIN };
    if (poll(&p, 1, timeout_ms) <= 0)
        return false;
    if (c->len == sizeof c->buf)
        return false;
    ssize_t n = recv(c->fd, c->buf + c->len, sizeof c->buf - c->len, 0);
    if (n <= 0) {
        c->eof = true;
        return false;
    }
    c->len += (size_t)n;
    return true;
}

static int get_line(conn *c, char *out, size_t size, int timeout_ms)
{
    for (;;) {
        char *nl = memchr(c->buf, '\n', c->len);
        if (nl) {
            size_t n = (size_t)(nl - c->buf);
            if (n >= size)
                n = size - 1;
            memcpy(out, c->buf, n);
            out[n] = '\0';
            size_t used = (size_t)(nl - c->buf) + 1;
            memmove(c->buf, c->buf + used, c->len - used);
            c->len -= used;
            return (int)n;
        }
        if (!fill(c, timeout_ms))
            return -1;
    }
}

static bool expect(conn *c, const char *want)
{
    char line[2048];
    if (get_line(c, line, sizeof line, WAIT_MS) < 0)
        return false;
    if (strcmp(line, want) != 0) {
        printf("  got \"%s\", wanted \"%s\"\n", line, want);
        return false;
    }
    return true;
}

static bool silent(conn *c, int ms)
{
    if (c->len > 0)
        return false;
    struct pollfd p = { .fd = c->fd, .events = POLLIN };
    return poll(&p, 1, ms) == 0;
}

static bool closed_by_server(conn *c)
{
    for (int i = 0; i < 50; i++) {
        if (c->eof)
            return true;
        c->len = 0;
        struct pollfd p = { .fd = c->fd, .events = POLLIN };
        if (poll(&p, 1, 100) > 0) {
            char tmp[256];
            ssize_t n = recv(c->fd, tmp, sizeof tmp, 0);
            if (n <= 0)
                return true;
        }
    }
    return false;
}

static unsigned welcome_id(conn *c)
{
    char line[64];
    unsigned id = 0;
    if (get_line(c, line, sizeof line, WAIT_MS) >= 0 && sscanf(line, "welcome %u", &id) == 1)
        return id;
    return 0;
}

static void scenario_echo(void)
{
    conn *a = dial();
    conn *b = dial();
    CHECK(a && b);
    if (!a || !b)
        return;
    put(a, "hello\n");
    CHECK(expect(a, "echo: hello"));
    put(b, "one\ntwo\n");
    CHECK(expect(b, "echo: one"));
    CHECK(expect(b, "echo: two"));
    put(a, "par");
    sleep_ms(100);
    CHECK(silent(a, 100));
    put(a, "tial\n");
    CHECK(expect(a, "echo: partial"));
    put(a, "crlf\r\n");
    CHECK(expect(a, "echo: crlf"));
    put(a, "\n");
    CHECK(silent(a, 150));
    put(a, "x\n");
    CHECK(expect(a, "echo: x"));
    CHECK(silent(b, 100));

    char big[100];
    bool ok = true;
    for (int i = 0; i < 200; i++) {
        char line[128];
        memset(line, 'a' + i % 26, 99);
        line[99] = '\n';
        line[100] = '\0';
        put(b, line);
    }
    for (int i = 0; i < 200 && ok; i++) {
        memset(big, 'a' + i % 26, 99);
        big[99] = '\0';
        char want[128];
        snprintf(want, sizeof want, "echo: %s", big);
        ok = expect(b, want);
    }
    CHECK(ok);

    char longline[2100];
    memset(longline, 'L', sizeof longline - 1);
    longline[sizeof longline - 1] = '\0';
    put(a, longline);
    CHECK(closed_by_server(a));
    put(b, "still\n");
    CHECK(expect(b, "echo: still"));

    hang_up(a);
    hang_up(b);
    conn *c = dial();
    CHECK(c != nullptr);
    if (c) {
        put(c, "again\n");
        CHECK(expect(c, "echo: again"));
        hang_up(c);
    }
}

static void scenario_chat(void)
{
    conn *a = dial();
    conn *b = dial();
    conn *c = dial();
    CHECK(a && b && c);
    if (!a || !b || !c)
        return;
    unsigned ia = welcome_id(a);
    unsigned ib = welcome_id(b);
    unsigned ic = welcome_id(c);
    CHECK(ia > 0 && ib > ia && ic > ib);
    char want[64];

    put(a, "hi\n");
    snprintf(want, sizeof want, "%u: hi", ia);
    CHECK(expect(b, want));
    CHECK(expect(c, want));
    CHECK(silent(a, 150));

    put(b, "one\ntwo\n");
    snprintf(want, sizeof want, "%u: one", ib);
    CHECK(expect(a, want));
    CHECK(expect(c, want));
    snprintf(want, sizeof want, "%u: two", ib);
    CHECK(expect(a, want));
    CHECK(expect(c, want));

    put(c, "spl");
    sleep_ms(100);
    CHECK(silent(a, 100));
    put(c, "it\r\n");
    snprintf(want, sizeof want, "%u: split", ic);
    CHECK(expect(a, want));
    CHECK(expect(b, want));
    put(c, "\n");
    CHECK(silent(a, 150));

    char longline[2100];
    memset(longline, 'L', sizeof longline - 1);
    longline[sizeof longline - 1] = '\0';
    put(b, longline);
    CHECK(closed_by_server(b));
    hang_up(b);

    put(a, "after\n");
    snprintf(want, sizeof want, "%u: after", ia);
    CHECK(expect(c, want));

    hang_up(c);
    sleep_ms(100);
    put(a, "alone\n");
    CHECK(silent(a, 150));
    conn *d = dial();
    CHECK(d != nullptr);
    if (d) {
        unsigned id = welcome_id(d);
        CHECK(id > ic);
        put(a, "late\n");
        snprintf(want, sizeof want, "%u: late", ia);
        CHECK(expect(d, want));
        hang_up(d);
    }
    hang_up(a);
}

static void scenario_many(void)
{
    constexpr int N = 300;
    conn *cs[N];
    bool all = true;
    for (int i = 0; i < N; i++) {
        cs[i] = dial();
        if (!cs[i] || welcome_id(cs[i]) == 0) {
            all = false;
            break;
        }
    }
    CHECK(all);
    if (!all)
        return;
    for (int i = 0; i < N; i++) {
        char msg[32];
        snprintf(msg, sizeof msg, "m%d\n", i);
        put(cs[i], msg);
    }
    int good = 0;
    for (int i = 0; i < N; i++) {
        static bool seen[N];
        memset(seen, 0, sizeof seen);
        int lines = 0;
        bool ok = true;
        for (int k = 0; k < N - 1 && ok; k++) {
            char line[64];
            unsigned id;
            int idx;
            if (get_line(cs[i], line, sizeof line, WAIT_MS) < 0 ||
                sscanf(line, "%u: m%d", &id, &idx) != 2 || idx < 0 || idx >= N || idx == i ||
                seen[idx]) {
                ok = false;
                break;
            }
            seen[idx] = true;
            lines++;
        }
        if (ok && lines == N - 1 && silent(cs[i], 0))
            good++;
    }
    CHECK(good == N);
    for (int i = 0; i < N; i++)
        hang_up(cs[i]);
}

static void scenario_slow(void)
{
    constexpr int LINES = 80000;
    conn *slow = dial();
    int rcv = 2048;
    if (slow)
        setsockopt(slow->fd, SOL_SOCKET, SO_RCVBUF, &rcv, sizeof rcv);
    conn *flood = dial();
    conn *reader = dial();
    CHECK(slow && flood && reader);
    if (!slow || !flood || !reader)
        return;
    unsigned id_flood = welcome_id(flood);
    welcome_id(reader);

    char line[128];
    memset(line, 'f', 99);
    line[99] = '\n';
    size_t sent = 0;
    size_t total = (size_t)LINES * 100;
    int got = 0;
    bool intact = true;
    time_t t0 = time(nullptr);
    char want_prefix[32];
    int plen = snprintf(want_prefix, sizeof want_prefix, "%u: ", id_flood);
    while (got < LINES && time(nullptr) - t0 < 30) {
        struct pollfd p[2] = {
            { .fd = flood->fd, .events = sent < total ? POLLOUT : 0 },
            { .fd = reader->fd, .events = POLLIN },
        };
        if (poll(p, 2, 1000) < 0)
            break;
        if (p[0].revents & POLLOUT) {
            size_t off = sent % 100;
            ssize_t w = send(flood->fd, line + off, 100 - off, MSG_NOSIGNAL | MSG_DONTWAIT);
            if (w > 0)
                sent += (size_t)w;
        }
        if (p[1].revents & POLLIN) {
            if (reader->len < sizeof reader->buf)
                fill(reader, 0);
            char out[256];
            char *nl;
            while ((nl = memchr(reader->buf, '\n', reader->len)) != nullptr) {
                int n = get_line(reader, out, sizeof out, 0);
                if (n != plen + 99 || strncmp(out, want_prefix, (size_t)plen) != 0)
                    intact = false;
                got++;
            }
        }
    }
    CHECK(got == LINES);
    CHECK(intact);
    put(flood, "ping\n");
    char want[64];
    snprintf(want, sizeof want, "%u: ping", id_flood);
    CHECK(expect(reader, want));

    bool dropped = false;
    char tmp[65536];
    time_t t1 = time(nullptr);
    while (!dropped && time(nullptr) - t1 < 20) {
        struct pollfd p = { .fd = slow->fd, .events = POLLIN };
        if (poll(&p, 1, 100) > 0) {
            ssize_t n = recv(slow->fd, tmp, sizeof tmp, MSG_DONTWAIT);
            if (n == 0 || (n < 0 && errno != EAGAIN && errno != EINTR))
                dropped = true;
        }
    }
    CHECK(dropped);
    hang_up(slow);
    hang_up(flood);
    hang_up(reader);
}

int main(int argc, char *argv[])
{
    if (argc != 4) {
        fprintf(stderr, "usage: %s echo|chat|many|slow <host> <port>\n", argv[0]);
        return 2;
    }
    g_host = argv[2];
    g_port = argv[3];
    if (strcmp(argv[1], "echo") == 0)
        scenario_echo();
    else if (strcmp(argv[1], "chat") == 0)
        scenario_chat();
    else if (strcmp(argv[1], "many") == 0)
        scenario_many();
    else if (strcmp(argv[1], "slow") == 0)
        scenario_slow();
    else
        return 2;
    printf("%d passed, %d failed\n", passed, failed);
    return failed != 0;
}
