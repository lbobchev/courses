#ifndef HTTP_H
#define HTTP_H

#include <stddef.h>

constexpr size_t HTTP_MAX_HEADER = 8192;
constexpr size_t HTTP_MAX_TARGET = 1024;

typedef enum {
    HTTP_PARSE_OK,
    HTTP_PARSE_INCOMPLETE,
    HTTP_PARSE_BAD_REQUEST,
    HTTP_PARSE_URI_TOO_LONG,
    HTTP_PARSE_HEADER_TOO_LARGE,
    HTTP_PARSE_VERSION,
} http_parse_result;

typedef struct {
    char method[8];
    char target[HTTP_MAX_TARGET];
    int version_minor;
    bool has_host;
    bool connection_close;
    bool connection_keep_alive;
    size_t content_length;
    size_t header_len;
} http_request;

http_parse_result http_parse_request(const char *buf, size_t len, http_request *req);
int http_status_for(http_parse_result result);
const char *http_reason(int status);
const char *http_mime_type(const char *path);
bool http_should_keep_alive(const http_request *req);
int http_url_decode(const char *in, size_t in_len, char *out, size_t out_size);
bool http_path_is_safe(const char *path);
size_t http_format_head(char *buf, size_t size, int status, const char *content_type,
                        size_t content_length, bool keep_alive, const char *extra_headers);

#endif
