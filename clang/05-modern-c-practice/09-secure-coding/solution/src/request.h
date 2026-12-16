#ifndef REQUEST_H
#define REQUEST_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#define RECORDS_MAX_BYTES (16u * 1024u * 1024u)
#define HEADER_SIZE 8u

typedef struct header {
    uint8_t version;
    uint8_t flags;
    uint16_t body_len;
    uint32_t request_id;
} header;

typedef struct session {
    char *token;
    size_t token_len;
} session;

int parse_header(const uint8_t *buf, size_t len, header *h);
int copy_field(char *dst, size_t cap, const uint8_t *src, size_t n);
void *records_new(uint32_t count, uint32_t rec_size);
int read_prefixed(const uint8_t *buf, size_t len, uint8_t *out, size_t out_cap, size_t *out_len);
int log_line(char *out, size_t cap, const char *user);
int session_open(session *s, const char *token);
int session_rotate(session *s, char suffix);
void session_close(session *s);
bool path_is_safe(const char *path);

#endif
