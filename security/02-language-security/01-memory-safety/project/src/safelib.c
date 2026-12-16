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
    /* TODO(1): read the value before the node is freed. */
    if (head == nullptr || *head == nullptr || out == nullptr) {
        return -1;
    }
    node *n = *head;
    *head = n->next;
    free(n);
    *out = n->value;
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
    if (dst == nullptr || dst_size == 0 || src == nullptr) {
        return -1;
    }
    /* TODO(2): reject a name that does not fit (with its terminator). Leave dst empty on error. */
    strcpy(dst, src);
    return 0;
}

table *table_new(size_t count, size_t elem_size)
{
    /* TODO(3): check count * elem_size for overflow with ckd_mul. Reject zero sizes. */
    size_t total = count * elem_size;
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
    /* TODO(4): never use user text as a format string. */
    char fmt[128];
    snprintf(fmt, sizeof fmt, "event: %s", user_msg);
    int n = snprintf(out, out_size, fmt);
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
    if (field == nullptr) {
        return -1;
    }
    /* TODO(5): field has field_len bytes and no terminator. Always terminate dst. */
    strncpy(dst, (const char *)field, dst_size);
    return (int)strlen(dst);
}
