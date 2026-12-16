#include "request.h"

#include <stdckdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

int parse_header(const uint8_t *buf, size_t len, header *h)
{
    if (buf == nullptr || h == nullptr || len < HEADER_SIZE || buf[0] != 1) {
        return -1;
    }
    h->version = buf[0];
    h->flags = buf[1];
    h->body_len = (uint16_t)((buf[2] << 8) | buf[3]);
    h->request_id = (uint32_t)buf[4] << 24 | (uint32_t)buf[5] << 16 | (uint32_t)buf[6] << 8 | buf[7];
    return 0;
}

int copy_field(char *dst, size_t cap, const uint8_t *src, size_t n)
{
    if (dst == nullptr || src == nullptr || cap == 0 || n >= cap) {
        return -1;
    }
    memcpy(dst, src, n);
    dst[n] = '\0';
    return 0;
}

void *records_new(uint32_t count, uint32_t rec_size)
{
    size_t total;
    if (count == 0 || rec_size == 0 || ckd_mul(&total, (size_t)count, (size_t)rec_size) ||
        total > RECORDS_MAX_BYTES) {
        return nullptr;
    }
    return calloc(count, rec_size);
}

int read_prefixed(const uint8_t *buf, size_t len, uint8_t *out, size_t out_cap, size_t *out_len)
{
    if (buf == nullptr || out == nullptr || out_len == nullptr || len < 2) {
        return -1;
    }
    size_t n = (size_t)((buf[0] << 8) | buf[1]);
    if (n > out_cap || n > len - 2) {
        return -1;
    }
    memcpy(out, buf + 2, n);
    *out_len = n;
    return 0;
}

int log_line(char *out, size_t cap, const char *user)
{
    if (out == nullptr || user == nullptr || cap == 0) {
        return -1;
    }
    int n = snprintf(out, cap, "log: %s", user);
    return (n < 0 || (size_t)n >= cap) ? -1 : 0;
}

int session_open(session *s, const char *token)
{
    if (s == nullptr || token == nullptr) {
        return -1;
    }
    size_t n = strlen(token);
    char *copy = malloc(n + 1);
    if (copy == nullptr) {
        return -1;
    }
    memcpy(copy, token, n + 1);
    s->token = copy;
    s->token_len = n;
    return 0;
}

int session_rotate(session *s, char suffix)
{
    char *fresh = malloc(s->token_len + 2);
    if (fresh == nullptr) {
        return -1;
    }
    memcpy(fresh, s->token, s->token_len);
    fresh[s->token_len] = suffix;
    fresh[s->token_len + 1] = '\0';
    free(s->token);
    s->token = fresh;
    s->token_len++;
    return 0;
}

void session_close(session *s)
{
    if (s == nullptr) {
        return;
    }
    free(s->token);
    s->token = nullptr;
    s->token_len = 0;
}

bool path_is_safe(const char *path)
{
    if (path == nullptr || path[0] == '\0' || path[0] == '/') {
        return false;
    }
    const char *p = path;
    while (*p != '\0') {
        const char *end = p;
        while (*end != '\0' && *end != '/') {
            if (*end == '\\' || (unsigned char)*end < 0x20) {
                return false;
            }
            end++;
        }
        if (end - p == 2 && p[0] == '.' && p[1] == '.') {
            return false;
        }
        p = *end == '/' ? end + 1 : end;
    }
    return true;
}
