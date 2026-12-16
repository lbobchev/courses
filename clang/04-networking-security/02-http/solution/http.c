#include "http.h"

#include <ctype.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <strings.h>

static const char *find_crlf2(const char *buf, size_t len)
{
    for (size_t i = 0; i + 3 < len; i++)
        if (buf[i] == '\r' && buf[i + 1] == '\n' && buf[i + 2] == '\r' && buf[i + 3] == '\n')
            return buf + i;
    return nullptr;
}

static bool is_token_char(unsigned char c)
{
    return isalnum(c) || strchr("!#$%&'*+-.^_`|~", c) != nullptr;
}

static bool equals_ci(const char *s, size_t n, const char *lit)
{
    return strlen(lit) == n && strncasecmp(s, lit, n) == 0;
}

static bool list_has_token(const char *v, size_t n, const char *token)
{
    size_t i = 0;
    while (i < n) {
        while (i < n && (v[i] == ' ' || v[i] == '\t' || v[i] == ','))
            i++;
        size_t start = i;
        while (i < n && v[i] != ',' && v[i] != ' ' && v[i] != '\t')
            i++;
        if (i > start && equals_ci(v + start, i - start, token))
            return true;
    }
    return false;
}

static http_parse_result parse_request_line(const char *line, size_t n, http_request *req)
{
    const char *sp1 = memchr(line, ' ', n);
    if (!sp1)
        return HTTP_PARSE_BAD_REQUEST;
    size_t mlen = (size_t)(sp1 - line);
    if (mlen == 0 || mlen >= sizeof req->method)
        return HTTP_PARSE_BAD_REQUEST;
    for (size_t i = 0; i < mlen; i++)
        if (!isupper((unsigned char)line[i]))
            return HTTP_PARSE_BAD_REQUEST;
    memcpy(req->method, line, mlen);
    req->method[mlen] = '\0';

    const char *t = sp1 + 1;
    const char *end = line + n;
    const char *sp2 = memchr(t, ' ', (size_t)(end - t));
    if (!sp2)
        return HTTP_PARSE_BAD_REQUEST;
    size_t tlen = (size_t)(sp2 - t);
    if (tlen >= HTTP_MAX_TARGET)
        return HTTP_PARSE_URI_TOO_LONG;
    if (tlen == 0 || t[0] != '/')
        return HTTP_PARSE_BAD_REQUEST;
    for (size_t i = 0; i < tlen; i++)
        if ((unsigned char)t[i] < 0x21 || (unsigned char)t[i] == 0x7F)
            return HTTP_PARSE_BAD_REQUEST;
    memcpy(req->target, t, tlen);
    req->target[tlen] = '\0';

    const char *v = sp2 + 1;
    size_t vlen = (size_t)(end - v);
    if (vlen != 8 || strncmp(v, "HTTP/", 5) != 0 || !isdigit((unsigned char)v[5]) ||
        v[6] != '.' || !isdigit((unsigned char)v[7]))
        return HTTP_PARSE_BAD_REQUEST;
    if (v[5] != '1' || (v[7] != '0' && v[7] != '1'))
        return HTTP_PARSE_VERSION;
    req->version_minor = v[7] - '0';
    return HTTP_PARSE_OK;
}

static http_parse_result parse_header_line(const char *line, size_t n, http_request *req)
{
    const char *colon = memchr(line, ':', n);
    if (!colon || colon == line)
        return HTTP_PARSE_BAD_REQUEST;
    size_t nlen = (size_t)(colon - line);
    for (size_t i = 0; i < nlen; i++)
        if (!is_token_char((unsigned char)line[i]))
            return HTTP_PARSE_BAD_REQUEST;

    const char *v = colon + 1;
    const char *vend = line + n;
    while (v < vend && (*v == ' ' || *v == '\t'))
        v++;
    while (vend > v && (vend[-1] == ' ' || vend[-1] == '\t'))
        vend--;
    size_t vlen = (size_t)(vend - v);

    if (equals_ci(line, nlen, "host")) {
        if (vlen == 0)
            return HTTP_PARSE_BAD_REQUEST;
        req->has_host = true;
    } else if (equals_ci(line, nlen, "connection")) {
        if (list_has_token(v, vlen, "close"))
            req->connection_close = true;
        if (list_has_token(v, vlen, "keep-alive"))
            req->connection_keep_alive = true;
    } else if (equals_ci(line, nlen, "content-length")) {
        if (vlen == 0 || vlen > 9)
            return HTTP_PARSE_BAD_REQUEST;
        size_t value = 0;
        for (size_t i = 0; i < vlen; i++) {
            if (!isdigit((unsigned char)v[i]))
                return HTTP_PARSE_BAD_REQUEST;
            value = value * 10 + (size_t)(v[i] - '0');
        }
        req->content_length = value;
    } else if (equals_ci(line, nlen, "transfer-encoding")) {
        return HTTP_PARSE_BAD_REQUEST;
    }
    return HTTP_PARSE_OK;
}

http_parse_result http_parse_request(const char *buf, size_t len, http_request *req)
{
    const char *end = find_crlf2(buf, len);
    if (!end)
        return len >= HTTP_MAX_HEADER ? HTTP_PARSE_HEADER_TOO_LARGE : HTTP_PARSE_INCOMPLETE;
    size_t head = (size_t)(end - buf) + 4;
    if (head > HTTP_MAX_HEADER)
        return HTTP_PARSE_HEADER_TOO_LARGE;
    if (memchr(buf, '\0', head))
        return HTTP_PARSE_BAD_REQUEST;

    *req = (http_request){ .header_len = head };

    const char *line = buf;
    const char *block_end = end + 2;
    const char *eol = memmem(line, (size_t)(block_end - line), "\r\n", 2);
    http_parse_result r = parse_request_line(line, (size_t)(eol - line), req);
    if (r != HTTP_PARSE_OK)
        return r;
    line = eol + 2;

    while (line < block_end) {
        eol = memmem(line, (size_t)(block_end - line), "\r\n", 2);
        if (!eol)
            return HTTP_PARSE_BAD_REQUEST;
        size_t n = (size_t)(eol - line);
        if (n == 0)
            break;
        if (line[0] == ' ' || line[0] == '\t')
            return HTTP_PARSE_BAD_REQUEST;
        for (size_t i = 0; i < n; i++)
            if (line[i] == '\r' || line[i] == '\n')
                return HTTP_PARSE_BAD_REQUEST;
        r = parse_header_line(line, n, req);
        if (r != HTTP_PARSE_OK)
            return r;
        line = eol + 2;
    }

    if (req->version_minor == 1 && !req->has_host)
        return HTTP_PARSE_BAD_REQUEST;
    return HTTP_PARSE_OK;
}

int http_status_for(http_parse_result result)
{
    switch (result) {
    case HTTP_PARSE_OK:
    case HTTP_PARSE_INCOMPLETE:
        return 0;
    case HTTP_PARSE_BAD_REQUEST:
        return 400;
    case HTTP_PARSE_URI_TOO_LONG:
        return 414;
    case HTTP_PARSE_HEADER_TOO_LARGE:
        return 431;
    case HTTP_PARSE_VERSION:
        return 505;
    }
    return 400;
}

const char *http_reason(int status)
{
    switch (status) {
    case 200:
        return "OK";
    case 400:
        return "Bad Request";
    case 403:
        return "Forbidden";
    case 404:
        return "Not Found";
    case 405:
        return "Method Not Allowed";
    case 414:
        return "URI Too Long";
    case 431:
        return "Request Header Fields Too Large";
    case 500:
        return "Internal Server Error";
    case 501:
        return "Not Implemented";
    case 505:
        return "HTTP Version Not Supported";
    default:
        return "Unknown";
    }
}

const char *http_mime_type(const char *path)
{
    static const struct {
        const char *ext;
        const char *type;
    } table[] = {
        { "html", "text/html; charset=utf-8" },
        { "htm", "text/html; charset=utf-8" },
        { "txt", "text/plain; charset=utf-8" },
        { "css", "text/css; charset=utf-8" },
        { "js", "text/javascript; charset=utf-8" },
        { "json", "application/json" },
        { "png", "image/png" },
        { "jpg", "image/jpeg" },
        { "jpeg", "image/jpeg" },
        { "gif", "image/gif" },
        { "svg", "image/svg+xml" },
        { "ico", "image/x-icon" },
        { "pdf", "application/pdf" },
        { "wasm", "application/wasm" },
    };
    const char *slash = strrchr(path, '/');
    const char *dot = strrchr(slash ? slash : path, '.');
    if (!dot)
        return "application/octet-stream";
    for (size_t i = 0; i < sizeof table / sizeof table[0]; i++)
        if (strcasecmp(dot + 1, table[i].ext) == 0)
            return table[i].type;
    return "application/octet-stream";
}

bool http_should_keep_alive(const http_request *req)
{
    if (req->connection_close)
        return false;
    if (req->version_minor == 1)
        return true;
    return req->connection_keep_alive;
}

static int hex_value(char c)
{
    if (c >= '0' && c <= '9')
        return c - '0';
    if (c >= 'a' && c <= 'f')
        return c - 'a' + 10;
    if (c >= 'A' && c <= 'F')
        return c - 'A' + 10;
    return -1;
}

int http_url_decode(const char *in, size_t in_len, char *out, size_t out_size)
{
    size_t o = 0;
    for (size_t i = 0; i < in_len; i++) {
        char c = in[i];
        if (c == '%') {
            if (i + 2 >= in_len)
                return -1;
            int hi = hex_value(in[i + 1]);
            int lo = hex_value(in[i + 2]);
            if (hi < 0 || lo < 0)
                return -1;
            c = (char)(hi * 16 + lo);
            if (c == '\0')
                return -1;
            i += 2;
        }
        if (o + 1 >= out_size)
            return -1;
        out[o++] = c;
    }
    if (o >= out_size)
        return -1;
    out[o] = '\0';
    return (int)o;
}

bool http_path_is_safe(const char *path)
{
    if (path[0] != '/')
        return false;
    size_t seg_len = 0;
    for (const char *p = path + 1;; p++) {
        unsigned char c = (unsigned char)*p;
        if (c == '/' || c == '\0') {
            if (seg_len == 2 && p[-2] == '.' && p[-1] == '.')
                return false;
            seg_len = 0;
            if (c == '\0')
                return true;
            continue;
        }
        if (c < 0x20 || c == 0x7F || c == '\\')
            return false;
        seg_len++;
    }
}

size_t http_format_head(char *buf, size_t size, int status, const char *content_type,
                        size_t content_length, bool keep_alive, const char *extra_headers)
{
    int n = snprintf(buf, size,
                     "HTTP/1.1 %d %s\r\n"
                     "Content-Type: %s\r\n"
                     "Content-Length: %zu\r\n"
                     "Connection: %s\r\n"
                     "%s"
                     "\r\n",
                     status, http_reason(status), content_type, content_length,
                     keep_alive ? "keep-alive" : "close", extra_headers ? extra_headers : "");
    if (n < 0 || (size_t)n >= size)
        return 0;
    return (size_t)n;
}
