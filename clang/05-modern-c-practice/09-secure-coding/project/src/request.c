#include "request.h"

#include <stdckdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

int parse_header(const uint8_t *buf, size_t len, header *h)
{
    /* TODO(1): audit this function. It reads 8 bytes with no length check. Reject short input,
       a null pointer, and a version other than 1. Fields are big endian. */
    h->version = buf[0];
    h->flags = buf[1];
    h->body_len = (uint16_t)((buf[2] << 8) | buf[3]);
    h->request_id = (uint32_t)buf[4] << 24 | (uint32_t)buf[5] << 16 | (uint32_t)buf[6] << 8 | buf[7];
    (void)len;
    return 0;
}

int copy_field(char *dst, size_t cap, const uint8_t *src, size_t n)
{
    /* TODO(2): audit this function. The copy does not check the size of dst.
       Return -1 when the text and its terminator do not fit, and for null pointers or cap 0. */
    memcpy(dst, src, n);
    dst[n] = '\0';
    (void)cap;
    return 0;
}

void *records_new(uint32_t count, uint32_t rec_size)
{
    /* TODO(3): audit this function. The 32-bit product can wrap. Return nullptr for a zero count or
       size, for an overflow, and for more than RECORDS_MAX_BYTES. Otherwise return zeroed memory. */
    uint32_t bytes = count * rec_size;
    if (bytes == 0) {
        return nullptr;
    }
    return calloc(1, bytes);
}

int read_prefixed(const uint8_t *buf, size_t len, uint8_t *out, size_t out_cap, size_t *out_len)
{
    /* TODO(4): audit this function. The 16-bit length is read as a signed value.
       Return -1 for null pointers, input shorter than 2 bytes, and a length that does not fit
       in out_cap or in the rest of the input. */
    int16_t n = (int16_t)((buf[0] << 8) | buf[1]);
    if (n > (int)out_cap || 2 + n > (int)len) {
        return -1;
    }
    memcpy(out, buf + 2, (size_t)n);
    *out_len = (size_t)n;
    return 0;
}

int log_line(char *out, size_t cap, const char *user)
{
    /* TODO(5): audit this function. The user text is used as a format string.
       Write "log: " followed by the text. Return -1 on truncation or for null pointers. */
    int n = snprintf(out, cap, "log: ");
    if (n < 0 || (size_t)n >= cap) {
        return -1;
    }
    snprintf(out + n, cap - (size_t)n, user);
    return 0;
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
    /* TODO(6): audit this function. It reads the old token after it frees it. */
    char *fresh = malloc(s->token_len + 2);
    if (fresh == nullptr) {
        return -1;
    }
    free(s->token);
    memcpy(fresh, s->token, s->token_len);
    fresh[s->token_len] = suffix;
    fresh[s->token_len + 1] = '\0';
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
    /* TODO(7): audit this function. It only looks at the start of the path.
       Reject null, empty, absolute paths, a backslash, control characters, and any ".." component
       (at the start, in the middle, or at the end). A name such as "..hidden" or "a..b" is fine. */
    return strncmp(path, "../", 3) != 0 && path[0] != '/';
}
