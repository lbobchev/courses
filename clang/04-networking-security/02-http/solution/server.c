#include "server.h"

#include "http.h"
#include "net.h"

#include <errno.h>
#include <fcntl.h>
#include <limits.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <sys/stat.h>
#include <sys/time.h>
#include <unistd.h>

constexpr int MAX_REQUESTS_PER_CONNECTION = 100;
constexpr int READ_TIMEOUT_SEC = 5;
constexpr size_t FILE_CHUNK = 16384;

static void send_error(int fd, int status, bool keep_alive, const char *extra)
{
    char body[256];
    int bl = snprintf(body, sizeof body,
                      "<html><body><h1>%d %s</h1></body></html>\n", status, http_reason(status));
    char head[512];
    size_t hl = http_format_head(head, sizeof head, status, "text/html; charset=utf-8",
                                 (size_t)bl, keep_alive, extra);
    if (hl > 0 && net_send_all(fd, head, hl) >= 0)
        (void)net_send_all(fd, body, (size_t)bl);
}

static bool resolve_in_root(const char *root_real, const char *path, char *out, size_t out_size)
{
    char joined[PATH_MAX];
    int n = snprintf(joined, sizeof joined, "%s%s", root_real, path);
    if (n < 0 || (size_t)n >= sizeof joined)
        return false;
    char resolved[PATH_MAX];
    if (!realpath(joined, resolved))
        return false;
    size_t rl = strlen(root_real);
    if (strncmp(resolved, root_real, rl) != 0 || (resolved[rl] != '/' && resolved[rl] != '\0'))
        return false;
    if (strlen(resolved) >= out_size)
        return false;
    strcpy(out, resolved);
    return true;
}

static bool send_file(int fd, int file_fd, size_t size, const char *type, bool head_only,
                      bool keep_alive)
{
    char head[512];
    size_t hl = http_format_head(head, sizeof head, 200, type, size, keep_alive, nullptr);
    if (hl == 0 || net_send_all(fd, head, hl) < 0)
        return false;
    if (head_only)
        return true;
    char chunk[FILE_CHUNK];
    size_t left = size;
    while (left > 0) {
        ssize_t r = read(file_fd, chunk, left < sizeof chunk ? left : sizeof chunk);
        if (r < 0 && errno == EINTR)
            continue;
        if (r <= 0)
            return false;
        if (net_send_all(fd, chunk, (size_t)r) < 0)
            return false;
        left -= (size_t)r;
    }
    return true;
}

static int handle_request(int fd, const char *root_real, const http_request *req, bool keep_alive)
{
    bool is_head = strcmp(req->method, "HEAD") == 0;
    if (!is_head && strcmp(req->method, "GET") != 0) {
        static const char *const known[] = { "POST", "PUT", "DELETE", "PATCH", "OPTIONS",
                                             "TRACE", "CONNECT" };
        for (size_t i = 0; i < sizeof known / sizeof known[0]; i++) {
            if (strcmp(req->method, known[i]) == 0) {
                send_error(fd, 405, keep_alive, "Allow: GET, HEAD\r\n");
                return 405;
            }
        }
        send_error(fd, 501, keep_alive, nullptr);
        return 501;
    }

    char raw[HTTP_MAX_TARGET];
    size_t rl = strcspn(req->target, "?#");
    memcpy(raw, req->target, rl);
    raw[rl] = '\0';

    char path[HTTP_MAX_TARGET + 16];
    int pl = http_url_decode(raw, rl, path, HTTP_MAX_TARGET);
    if (pl < 0 || !http_path_is_safe(path)) {
        send_error(fd, 400, false, nullptr);
        return 400;
    }
    if (path[pl - 1] == '/')
        strcat(path, "index.html");

    char file[PATH_MAX];
    if (!resolve_in_root(root_real, path, file, sizeof file)) {
        send_error(fd, 404, keep_alive, nullptr);
        return 404;
    }
    int file_fd = open(file, O_RDONLY | O_NOFOLLOW | O_CLOEXEC);
    if (file_fd < 0) {
        int status = errno == EACCES ? 403 : 404;
        send_error(fd, status, keep_alive, nullptr);
        return status;
    }
    struct stat st;
    if (fstat(file_fd, &st) < 0 || !S_ISREG(st.st_mode)) {
        close(file_fd);
        send_error(fd, 404, keep_alive, nullptr);
        return 404;
    }
    bool ok = send_file(fd, file_fd, (size_t)st.st_size, http_mime_type(file), is_head, keep_alive);
    close(file_fd);
    return ok ? 200 : -1;
}

int http_serve_connection(int fd, const char *root)
{
    char root_real[PATH_MAX];
    if (!realpath(root, root_real))
        return -1;

    struct timeval tv = { .tv_sec = READ_TIMEOUT_SEC };
    setsockopt(fd, SOL_SOCKET, SO_RCVTIMEO, &tv, sizeof tv);

    char buf[HTTP_MAX_HEADER];
    size_t have = 0;
    for (int served = 0; served < MAX_REQUESTS_PER_CONNECTION; served++) {
        http_request req;
        http_parse_result pr;
        while ((pr = http_parse_request(buf, have, &req)) == HTTP_PARSE_INCOMPLETE) {
            ssize_t n = recv(fd, buf + have, sizeof buf - have, 0);
            if (n < 0 && errno == EINTR)
                continue;
            if (n <= 0)
                return n == 0 ? 0 : -1;
            have += (size_t)n;
        }
        if (pr != HTTP_PARSE_OK) {
            int status = http_status_for(pr);
            send_error(fd, status, false, nullptr);
            printf("%d (bad request)\n", status);
            fflush(stdout);
            return 0;
        }
        if (req.content_length > 0) {
            send_error(fd, 400, false, nullptr);
            printf("%s %s -> 400 (body not supported)\n", req.method, req.target);
            fflush(stdout);
            return 0;
        }

        bool keep_alive = http_should_keep_alive(&req);
        int status = handle_request(fd, root_real, &req, keep_alive);
        printf("%s %s -> %d\n", req.method, req.target, status);
        fflush(stdout);
        if (status < 0 || status == 400 || !keep_alive)
            return status < 0 ? -1 : 0;

        memmove(buf, buf + req.header_len, have - req.header_len);
        have -= req.header_len;
    }
    return 0;
}
