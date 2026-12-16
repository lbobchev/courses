#include "pathutil.h"

#include <arpa/inet.h>
#include <errno.h>
#include <fcntl.h>
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/epoll.h>
#include <sys/socket.h>
#include <sys/stat.h>
#include <time.h>
#include <unistd.h>

constexpr size_t REQ_MAX = 8192;
constexpr size_t PATH_BUF = 2048;
constexpr off_t FILE_MAX = 16 * 1024 * 1024;

static int sandbox_fd = -1;
static bool use_openat2 = true;

static void log_msg(const char *fmt, ...)
{
    va_list args;
    va_start(args, fmt);
    char text[512];
    vsnprintf(text, sizeof text, fmt, args);
    va_end(args);
    for (char *p = text; *p; p++)
        if ((unsigned char)*p < 0x20 || *p == 0x7f)
            *p = '?';
    time_t now = time(nullptr);
    struct tm tm;
    char stamp[32];
    localtime_r(&now, &tm);
    strftime(stamp, sizeof stamp, "%Y-%m-%d %H:%M:%S", &tm);
    printf("[%s] %s\n", stamp, text);
    fflush(stdout);
}

static const char *mime_type(const char *path)
{
    static const struct {
        const char *ext;
        const char *type;
    } table[] = {
        {".html", "text/html"}, {".htm", "text/html"},
        {".txt", "text/plain"}, {".css", "text/css"},
        {".js", "application/javascript"}, {".json", "application/json"},
        {".png", "image/png"}, {".jpg", "image/jpeg"},
        {".gif", "image/gif"}, {".pdf", "application/pdf"},
    };
    const char *dot = strrchr(path, '.');
    if (dot)
        for (size_t i = 0; i < sizeof table / sizeof table[0]; i++)
            if (strcmp(dot, table[i].ext) == 0)
                return table[i].type;
    return "application/octet-stream";
}

static bool send_all(int fd, const void *data, size_t len)
{
    const char *p = data;
    while (len > 0) {
        ssize_t n = send(fd, p, len, MSG_NOSIGNAL);
        if (n < 0 && errno == EINTR)
            continue;
        if (n <= 0)
            return false;
        p += n;
        len -= (size_t)n;
    }
    return true;
}

static void send_response(int fd, int status, const char *reason, const char *type,
                          const char *body, size_t len)
{
    char head[512];
    int n = snprintf(head, sizeof head,
                     "HTTP/1.1 %d %s\r\nContent-Type: %s\r\nContent-Length: %zu\r\n"
                     "X-Content-Type-Options: nosniff\r\nConnection: close\r\n\r\n",
                     status, reason, type, len);
    if (n > 0 && (size_t)n < sizeof head && send_all(fd, head, (size_t)n) && len > 0)
        send_all(fd, body, len);
}

static void send_error(int fd, int status, const char *reason)
{
    char body[128];
    int n = snprintf(body, sizeof body, "%d %s\n", status, reason);
    send_response(fd, status, reason, "text/plain", body, (size_t)n);
}

static bool read_request(int fd, char *buf, size_t size)
{
    size_t total = 0;
    while (total < size - 1) {
        ssize_t n = recv(fd, buf + total, size - 1 - total, 0);
        if (n < 0 && errno == EINTR)
            continue;
        if (n <= 0)
            break;
        total += (size_t)n;
        buf[total] = '\0';
        if (strstr(buf, "\r\n\r\n"))
            return true;
    }
    buf[total] = '\0';
    return strstr(buf, "\r\n\r\n") != nullptr;
}

static void serve_file(int client, const char *rel)
{
    int fd = open_beneath(sandbox_fd, rel, use_openat2);
    if (fd < 0) {
        int err = errno;
        // TODO(4): treat EXDEV, ELOOP, EACCES, and EPERM as "denied" (403). Every other error is 404.
        bool denied = false;
        log_msg("%s %s: %s", denied ? "BLOCKED" : "MISS", rel, strerror(err));
        if (denied)
            send_error(client, 403, "Forbidden");
        else
            send_error(client, 404, "Not Found");
        return;
    }

    struct stat st;
    if (fstat(fd, &st) < 0 || !S_ISREG(st.st_mode)) {
        close(fd);
        send_error(client, 404, "Not Found");
        return;
    }
    if (st.st_size > FILE_MAX) {
        close(fd);
        send_error(client, 413, "Content Too Large");
        return;
    }

    char *body = malloc((size_t)st.st_size + 1);
    if (!body) {
        close(fd);
        send_error(client, 500, "Internal Server Error");
        return;
    }
    size_t got = 0;
    while (got < (size_t)st.st_size) {
        ssize_t r = read(fd, body + got, (size_t)st.st_size - got);
        if (r <= 0)
            break;
        got += (size_t)r;
    }
    close(fd);
    send_response(client, 200, "OK", mime_type(rel), body, got);
    free(body);
}

static void handle_client(int client)
{
    char req[REQ_MAX];
    if (!read_request(client, req, sizeof req)) {
        send_error(client, 400, "Bad Request");
        return;
    }

    char method[16], target[PATH_BUF], version[16];
    if (sscanf(req, "%15s %2047s %15s", method, target, version) != 3 ||
        strncmp(version, "HTTP/1.", 7) != 0) {
        send_error(client, 400, "Bad Request");
        return;
    }
    log_msg("%s %s", method, target);

    if (strcmp(method, "GET") != 0) {
        send_error(client, 501, "Not Implemented");
        return;
    }

    char *query = strpbrk(target, "?#");
    if (query)
        *query = '\0';

    char decoded[PATH_BUF];
    if (target[0] != '/' || url_decode(target, decoded, sizeof decoded) != 0) {
        send_error(client, 400, "Bad Request");
        return;
    }

    const char *rel = decoded;
    while (*rel == '/')
        rel++;
    if (*rel == '\0')
        rel = "index.html";
    serve_file(client, rel);
}

static int open_listener(unsigned short port)
{
    int fd = socket(AF_INET, SOCK_STREAM | SOCK_CLOEXEC, 0);
    if (fd < 0)
        return -1;
    int one = 1;
    setsockopt(fd, SOL_SOCKET, SO_REUSEADDR, &one, sizeof one);
    struct sockaddr_in addr = {.sin_family = AF_INET, .sin_port = htons(port)};
    addr.sin_addr.s_addr = htonl(INADDR_LOOPBACK);
    if (bind(fd, (struct sockaddr *)&addr, sizeof addr) < 0 || listen(fd, SOMAXCONN) < 0) {
        close(fd);
        return -1;
    }
    return fd;
}

int main(int argc, char *argv[])
{
    if (argc < 3 || argc > 4) {
        fprintf(stderr, "usage: %s PORT SANDBOX_DIR [fallback]\n", argv[0]);
        return 2;
    }
    char *end;
    long port = strtol(argv[1], &end, 10);
    if (*end != '\0' || port < 0 || port > 65535) {
        fprintf(stderr, "bad port: %s\n", argv[1]);
        return 2;
    }
    if (argc == 4 && strcmp(argv[3], "fallback") == 0)
        use_openat2 = false;
    else if (argc == 4)
        return 2;

    sandbox_fd = open(argv[2], O_RDONLY | O_DIRECTORY | O_CLOEXEC);
    if (sandbox_fd < 0) {
        perror("open sandbox");
        return 1;
    }
    if (use_openat2 && !openat2_available())
        use_openat2 = false;

    int listener = open_listener((unsigned short)port);
    if (listener < 0) {
        perror("listener");
        return 1;
    }
    struct sockaddr_in bound;
    socklen_t blen = sizeof bound;
    getsockname(listener, (struct sockaddr *)&bound, &blen);
    printf("listening on port %d (%s)\n", ntohs(bound.sin_port),
           use_openat2 ? "openat2" : "fallback");
    fflush(stdout);

    int ep = epoll_create1(EPOLL_CLOEXEC);
    struct epoll_event ev = {.events = EPOLLIN, .data.fd = listener};
    if (ep < 0 || epoll_ctl(ep, EPOLL_CTL_ADD, listener, &ev) < 0) {
        perror("epoll");
        return 1;
    }

    for (;;) {
        struct epoll_event out;
        int n = epoll_wait(ep, &out, 1, -1);
        if (n < 0 && errno == EINTR)
            continue;
        if (n < 0)
            break;
        int client = accept4(listener, nullptr, nullptr, SOCK_CLOEXEC);
        if (client < 0)
            continue;
        struct timeval tv = {.tv_sec = 2};
        setsockopt(client, SOL_SOCKET, SO_RCVTIMEO, &tv, sizeof tv);
        handle_client(client);
        close(client);
    }
    close(listener);
    return 1;
}
