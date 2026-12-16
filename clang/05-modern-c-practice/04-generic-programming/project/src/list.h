#ifndef LIST_H
#define LIST_H

#include <stdbool.h>
#include <stddef.h>

typedef struct list_node {
    struct list_node *prev;
    struct list_node *next;
} list_node;

typedef struct list {
    list_node head;
} list;

void list_init(list *l);
bool list_empty(const list *l);
size_t list_len(const list *l);
void list_push_back(list *l, list_node *n);
void list_push_front(list *l, list_node *n);
void list_remove(list_node *n);

#endif
