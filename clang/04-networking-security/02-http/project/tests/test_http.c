#include "../http.h"

#include <stdio.h>
#include <string.h>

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

#define PARSE(text, req) http_parse_request((text), strlen(text), &(req))

static void test_parse_ok(void)
{
    http_request r;
    const char *text = "GET /index.html HTTP/1.1\r\nHost: localhost:8080\r\nUser-Agent: t\r\n\r\n";
    CHECK(PARSE(text, r) == HTTP_PARSE_OK);
    CHECK(strcmp(r.method, "GET") == 0);
    CHECK(strcmp(r.target, "/index.html") == 0);
    CHECK(r.version_minor == 1);
    CHECK(r.has_host);
    CHECK(r.content_length == 0);
    CHECK(r.header_len == strlen(text));
    CHECK(http_should_keep_alive(&r));

    CHECK(PARSE("GET / HTTP/1.0\r\n\r\n", r) == HTTP_PARSE_OK);
    CHECK(r.version_minor == 0);
    CHECK(!r.has_host);
    CHECK(!http_should_keep_alive(&r));
    CHECK(PARSE("GET / HTTP/1.0\r\nConnection: keep-alive\r\n\r\n", r) == HTTP_PARSE_OK);
    CHECK(http_should_keep_alive(&r));
    CHECK(PARSE("GET / HTTP/1.1\r\nHost: a\r\nConnection: Close\r\n\r\n", r) == HTTP_PARSE_OK);
    CHECK(!http_should_keep_alive(&r));
    CHECK(PARSE("GET / HTTP/1.1\r\nHost: a\r\nConnection: TE, close\r\n\r\n", r) == HTTP_PARSE_OK);
    CHECK(r.connection_close);
}

static void test_parse_headers(void)
{
    http_request r;
    CHECK(PARSE("POST /x HTTP/1.1\r\nhOsT:   example.org  \r\ncontent-LENGTH: 42\r\n\r\n", r)
          == HTTP_PARSE_OK);
    CHECK(r.has_host);
    CHECK(r.content_length == 42);
    CHECK(PARSE("GET / HTTP/1.1\r\nHost: a\r\nContent-Length: -1\r\n\r\n", r) == HTTP_PARSE_BAD_REQUEST);
    CHECK(PARSE("GET / HTTP/1.1\r\nHost: a\r\nContent-Length: 12x\r\n\r\n", r) == HTTP_PARSE_BAD_REQUEST);
    CHECK(PARSE("GET / HTTP/1.1\r\nHost: a\r\nContent-Length: 99999999999\r\n\r\n", r)
          == HTTP_PARSE_BAD_REQUEST);
    CHECK(PARSE("GET / HTTP/1.1\r\nHost: a\r\nTransfer-Encoding: chunked\r\n\r\n", r)
          == HTTP_PARSE_BAD_REQUEST);
    CHECK(PARSE("GET / HTTP/1.1\r\nHost:\r\n\r\n", r) == HTTP_PARSE_BAD_REQUEST);
    CHECK(PARSE("GET / HTTP/1.1\r\n\r\n", r) == HTTP_PARSE_BAD_REQUEST);
    CHECK(PARSE("GET / HTTP/1.1\r\nHost a\r\n\r\n", r) == HTTP_PARSE_BAD_REQUEST);
    CHECK(PARSE("GET / HTTP/1.1\r\nHost: a\r\n folded\r\n\r\n", r) == HTTP_PARSE_BAD_REQUEST);
    CHECK(PARSE("GET / HTTP/1.1\r\nBad Name: x\r\nHost: a\r\n\r\n", r) == HTTP_PARSE_BAD_REQUEST);
    CHECK(PARSE("GET / HTTP/1.1\r\nHost: a\nX: y\r\n\r\n", r) == HTTP_PARSE_BAD_REQUEST);
}

static void test_parse_request_line(void)
{
    http_request r;
    CHECK(PARSE("GARBAGE\r\n\r\n", r) == HTTP_PARSE_BAD_REQUEST);
    CHECK(PARSE("GET /\r\n\r\n", r) == HTTP_PARSE_BAD_REQUEST);
    CHECK(PARSE("GET / HTTP/1.1 extra\r\nHost: a\r\n\r\n", r) == HTTP_PARSE_BAD_REQUEST);
    CHECK(PARSE("get / HTTP/1.0\r\n\r\n", r) == HTTP_PARSE_BAD_REQUEST);
    CHECK(PARSE("GET index.html HTTP/1.0\r\n\r\n", r) == HTTP_PARSE_BAD_REQUEST);
    CHECK(PARSE(" GET / HTTP/1.0\r\n\r\n", r) == HTTP_PARSE_BAD_REQUEST);
    CHECK(PARSE("GET  / HTTP/1.0\r\n\r\n", r) == HTTP_PARSE_BAD_REQUEST);
    CHECK(PARSE("VERYLONGMETHOD / HTTP/1.0\r\n\r\n", r) == HTTP_PARSE_BAD_REQUEST);
    CHECK(PARSE("GET / HTTP/2.0\r\n\r\n", r) == HTTP_PARSE_VERSION);
    CHECK(PARSE("GET / HTTP/1.2\r\n\r\n", r) == HTTP_PARSE_VERSION);
    CHECK(PARSE("GET / HTTP/x.y\r\n\r\n", r) == HTTP_PARSE_BAD_REQUEST);
    CHECK(PARSE("GET / HTTPS/1.1\r\n\r\n", r) == HTTP_PARSE_BAD_REQUEST);

    static const char nul[] = "GET /a\0b HTTP/1.0\r\n\r\n";
    CHECK(http_parse_request(nul, sizeof nul - 1, &r) == HTTP_PARSE_BAD_REQUEST);

    char longreq[HTTP_MAX_TARGET + 64];
    memset(longreq, 'a', sizeof longreq);
    memcpy(longreq, "GET /", 5);
    memcpy(longreq + 5 + HTTP_MAX_TARGET, " HTTP/1.0\r\n\r\n", 13);
    CHECK(http_parse_request(longreq, 5 + HTTP_MAX_TARGET + 13, &r) == HTTP_PARSE_URI_TOO_LONG);
}

static void test_parse_incomplete(void)
{
    http_request r;
    const char *full = "GET /a HTTP/1.1\r\nHost: h\r\n\r\n";
    for (size_t n = 0; n < strlen(full); n++)
        CHECK(http_parse_request(full, n, &r) == HTTP_PARSE_INCOMPLETE);
    CHECK(http_parse_request(full, strlen(full), &r) == HTTP_PARSE_OK);

    static char big[HTTP_MAX_HEADER + 100];
    memset(big, 'x', sizeof big);
    memcpy(big, "GET / HTTP/1.1\r\nHost: a\r\nX: ", 28);
    CHECK(http_parse_request(big, HTTP_MAX_HEADER - 1, &r) == HTTP_PARSE_INCOMPLETE);
    CHECK(http_parse_request(big, HTTP_MAX_HEADER, &r) == HTTP_PARSE_HEADER_TOO_LARGE);

    char two[128] = "GET /a HTTP/1.1\r\nHost: h\r\n\r\nGET /b HTTP/1.1\r\nHost: h\r\n\r\n";
    CHECK(http_parse_request(two, strlen(two), &r) == HTTP_PARSE_OK);
    CHECK(strcmp(r.target, "/a") == 0);
    CHECK(r.header_len == 28);
}

static void test_status(void)
{
    CHECK(http_status_for(HTTP_PARSE_BAD_REQUEST) == 400);
    CHECK(http_status_for(HTTP_PARSE_URI_TOO_LONG) == 414);
    CHECK(http_status_for(HTTP_PARSE_HEADER_TOO_LARGE) == 431);
    CHECK(http_status_for(HTTP_PARSE_VERSION) == 505);
    CHECK(strcmp(http_reason(200), "OK") == 0);
    CHECK(strcmp(http_reason(404), "Not Found") == 0);
    CHECK(strcmp(http_reason(405), "Method Not Allowed") == 0);
    CHECK(strcmp(http_reason(501), "Not Implemented") == 0);
    CHECK(strcmp(http_reason(799), "Unknown") == 0);
}

static void test_mime(void)
{
    CHECK(strcmp(http_mime_type("/a/index.html"), "text/html; charset=utf-8") == 0);
    CHECK(strcmp(http_mime_type("/a/INDEX.HTM"), "text/html; charset=utf-8") == 0);
    CHECK(strcmp(http_mime_type("/x.txt"), "text/plain; charset=utf-8") == 0);
    CHECK(strcmp(http_mime_type("/x.css"), "text/css; charset=utf-8") == 0);
    CHECK(strcmp(http_mime_type("/x.js"), "text/javascript; charset=utf-8") == 0);
    CHECK(strcmp(http_mime_type("/x.json"), "application/json") == 0);
    CHECK(strcmp(http_mime_type("/x.png"), "image/png") == 0);
    CHECK(strcmp(http_mime_type("/x.jpeg"), "image/jpeg") == 0);
    CHECK(strcmp(http_mime_type("/x.svg"), "image/svg+xml") == 0);
    CHECK(strcmp(http_mime_type("/x.bin"), "application/octet-stream") == 0);
    CHECK(strcmp(http_mime_type("/noext"), "application/octet-stream") == 0);
    CHECK(strcmp(http_mime_type("/dir.d/noext"), "application/octet-stream") == 0);
    CHECK(strcmp(http_mime_type("/x.html.bak"), "application/octet-stream") == 0);
}

static void test_decode(void)
{
    char out[32];
    CHECK(http_url_decode("/a%20b", 6, out, sizeof out) == 4);
    CHECK(strcmp(out, "/a b") == 0);
    CHECK(http_url_decode("/%2e%2E/x", 9, out, sizeof out) == 5);
    CHECK(strcmp(out, "/../x") == 0);
    CHECK(http_url_decode("/plain", 6, out, sizeof out) == 6);
    CHECK(http_url_decode("/a+b", 4, out, sizeof out) == 4);
    CHECK(strcmp(out, "/a+b") == 0);
    CHECK(http_url_decode("/%00x", 5, out, sizeof out) == -1);
    CHECK(http_url_decode("/%zz", 4, out, sizeof out) == -1);
    CHECK(http_url_decode("/%4", 3, out, sizeof out) == -1);
    CHECK(http_url_decode("/%", 2, out, sizeof out) == -1);
    CHECK(http_url_decode("/0123456789", 11, out, 8) == -1);
    CHECK(http_url_decode("/0123456", 8, out, 8) == -1);
    CHECK(http_url_decode("/012345", 7, out, 8) == 7);
}

static void test_safe_path(void)
{
    CHECK(http_path_is_safe("/"));
    CHECK(http_path_is_safe("/index.html"));
    CHECK(http_path_is_safe("/a/b/c.txt"));
    CHECK(http_path_is_safe("/a/.hidden"));
    CHECK(http_path_is_safe("/a/..b"));
    CHECK(http_path_is_safe("/a/b.."));
    CHECK(http_path_is_safe("/a/.../b"));
    CHECK(http_path_is_safe("/a/./b"));
    CHECK(!http_path_is_safe("/.."));
    CHECK(!http_path_is_safe("/../x"));
    CHECK(!http_path_is_safe("/a/../x"));
    CHECK(!http_path_is_safe("/a/.."));
    CHECK(!http_path_is_safe("/a/../"));
    CHECK(!http_path_is_safe("index.html"));
    CHECK(!http_path_is_safe(""));
    CHECK(!http_path_is_safe("/a\\b"));
    CHECK(!http_path_is_safe("/a\nb"));
    CHECK(!http_path_is_safe("/a\x7f"));
}

static void test_head(void)
{
    char buf[256];
    size_t n = http_format_head(buf, sizeof buf, 200, "text/plain", 5, false, nullptr);
    const char *want = "HTTP/1.1 200 OK\r\nContent-Type: text/plain\r\nContent-Length: 5\r\n"
                       "Connection: close\r\n\r\n";
    CHECK(n == strlen(want));
    CHECK(strcmp(buf, want) == 0);

    n = http_format_head(buf, sizeof buf, 405, "text/html", 0, true, "Allow: GET, HEAD\r\n");
    want = "HTTP/1.1 405 Method Not Allowed\r\nContent-Type: text/html\r\nContent-Length: 0\r\n"
           "Connection: keep-alive\r\nAllow: GET, HEAD\r\n\r\n";
    CHECK(n == strlen(want));
    CHECK(strcmp(buf, want) == 0);

    char tiny[20];
    CHECK(http_format_head(tiny, sizeof tiny, 200, "text/plain", 5, false, nullptr) == 0);
}

int main(void)
{
    test_parse_ok();
    test_parse_headers();
    test_parse_request_line();
    test_parse_incomplete();
    test_status();
    test_mime();
    test_decode();
    test_safe_path();
    test_head();
    printf("%d passed, %d failed\n", passed, failed);
    return failed != 0;
}
