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

[[maybe_unused]] static bool is_token_char(unsigned char c)
{
    return isalnum(c) || strchr("!#$%&'*+-.^_`|~", c) != nullptr;
}

[[maybe_unused]] static bool equals_ci(const char *s, size_t n, const char *lit)
{
    return strlen(lit) == n && strncasecmp(s, lit, n) == 0;
}

[[maybe_unused]] static bool list_has_token(const char *v, size_t n, const char *token)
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
    (void)line;
    (void)n;
    (void)req;
    // TODO(1): split "METHOD SP target SP HTTP/x.y". Fill req->method, req->target, req->version_minor.
    // Method: 1-7 upper-case letters. Target: starts with '/', no control chars or spaces, shorter than
    // HTTP_MAX_TARGET (else HTTP_PARSE_URI_TOO_LONG). Version: HTTP/1.0 or HTTP/1.1 (other digits:
    // HTTP_PARSE_VERSION; any other text: HTTP_PARSE_BAD_REQUEST).
    return HTTP_PARSE_BAD_REQUEST;
}

static http_parse_result parse_header_line(const char *line, size_t n, http_request *req)
{
    (void)line;
    (void)n;
    (void)req;
    // TODO(2): split "Name: value". The name is token characters only. Trim spaces around the value.
    // host: must not be empty, set has_host. connection: look for the tokens close and keep-alive.
    // content-length: 1-9 digits only, else HTTP_PARSE_BAD_REQUEST. transfer-encoding: reject.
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
    (void)path;
    // TODO(5): look at the extension of the last path segment, ignore case. Use a table:
    // html/htm, txt, css, js, json, png, jpg/jpeg, gif, svg, ico, pdf, wasm. Text types get "; charset=utf-8".
    return "";
}

bool http_should_keep_alive(const http_request *req)
{
    (void)req;
    // TODO(8): "Connection: close" wins. HTTP/1.1 keeps the connection by default. HTTP/1.0 needs keep-alive.
    return false;
}

[[maybe_unused]] static int hex_value(char c)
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
    (void)in;
    (void)in_len;
    (void)out;
    (void)out_size;
    // TODO(3): decode %XX (both hex cases). Return the decoded length, or -1 for a bad escape, an encoded
    // NUL, or output that does not fit with its terminator. Do not treat '+' as a space.
    return -1;
}

bool http_path_is_safe(const char *path)
{
    (void)path;
    // TODO(4): accept only paths that start with '/', have no ".." segment, no control characters, no backslash.
    return false;
}

size_t http_format_head(char *buf, size_t size, int status, const char *content_type,
                        size_t content_length, bool keep_alive, const char *extra_headers)
{
    (void)buf;
    (void)size;
    (void)status;
    (void)content_type;
    (void)content_length;
    (void)keep_alive;
    (void)extra_headers;
    // TODO(6): write the status line and the headers Content-Type, Content-Length, Connection (close or
    // keep-alive), then extra_headers, then the empty line. Every line ends with \r\n. Return the length, or 0 if it does not fit.
    return 0;
}
