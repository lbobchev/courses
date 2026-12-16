#ifndef SAFELIB_H
#define SAFELIB_H

#include <stddef.h>
#include <stdint.h>

typedef struct node {
    struct node *next;
    int value;
} node;

node *list_push(node *head, int value);
int list_pop(node **head, int *out);
void list_free(node *head);

int copy_name(char *dst, size_t dst_size, const char *src);

typedef struct table {
    size_t count;
    size_t elem_size;
    unsigned char *data;
} table;

table *table_new(size_t count, size_t elem_size);
void table_free(table *t);

int log_format(char *out, size_t out_size, const char *user_msg);

int read_label(char *dst, size_t dst_size, const unsigned char *field, size_t field_len);

#endif
