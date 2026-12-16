#include "safelib.h"

#include <stdckdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

node *list_push(node *head, int value)
{
    node *n = malloc(sizeof *n);
    if (n == nullptr) {
        return head;
    }
    n->next = head;
    n->value = value;
    return n;
}

int list_pop(node **head, int *out)
{
    if (head == nullptr || *head == nullptr || out == nullptr) {
        return -1;
    }
    node *n = *head;
    *out = n->value;
    *head = n->next;
    free(n);
    return 0;
}

void list_free(node *head)
{
    while (head != nullptr) {
        node *next = head->next;
        free(head);
        head = next;
    }
}

int copy_name(char *dst, size_t dst_size, const char *src)
{
    if (dst == nullptr || dst_size == 0) {
        return -1;
    }
    dst[0] = '\0';
    if (src == nullptr) {
        return -1;
    }
    size_t len = strnlen(src, dst_size);
    if (len >= dst_size) {
        return -1;
    }
    memcpy(dst, src, len + 1);
    return 0;
}

table *table_new(size_t count, size_t elem_size)
{
    size_t total;
    if (count == 0 || elem_size == 0 || ckd_mul(&total, count, elem_size)) {
        return nullptr;
    }
    table *t = malloc(sizeof *t);
    if (t == nullptr) {
        return nullptr;
    }
    t->data = calloc(1, total);
    if (t->data == nullptr) {
        free(t);
        return nullptr;
    }
    t->count = count;
    t->elem_size = elem_size;
    return t;
}

void table_free(table *t)
{
    if (t != nullptr) {
        free(t->data);
        free(t);
    }
}

int log_format(char *out, size_t out_size, const char *user_msg)
{
    if (out == nullptr || out_size == 0 || user_msg == nullptr) {
        return -1;
    }
    int n = snprintf(out, out_size, "event: %s", user_msg);
    if (n < 0 || (size_t)n >= out_size) {
        return -1;
    }
    return 0;
}

int read_label(char *dst, size_t dst_size, const unsigned char *field, size_t field_len)
{
    if (dst == nullptr || dst_size == 0) {
        return -1;
    }
    dst[0] = '\0';
    if (field == nullptr) {
        return -1;
    }
    size_t limit = field_len < dst_size - 1 ? field_len : dst_size - 1;
    const unsigned char *nul = memchr(field, '\0', limit);
    size_t n = nul != nullptr ? (size_t)(nul - field) : limit;
    memcpy(dst, field, n);
    dst[n] = '\0';
    return (int)n;
}
