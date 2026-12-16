#include "list.h"

void list_init(list *l)
{
    l->head.prev = &l->head;
    l->head.next = &l->head;
}

bool list_empty(const list *l)
{
    return l->head.next == &l->head;
}

size_t list_len(const list *l)
{
    size_t n = 0;
    for (const list_node *p = l->head.next; p != &l->head; p = p->next) {
        n++;
    }
    return n;
}

static void insert_between(list_node *n, list_node *prev, list_node *next)
{
    n->prev = prev;
    n->next = next;
    prev->next = n;
    next->prev = n;
}

void list_push_back(list *l, list_node *n)
{
    insert_between(n, l->head.prev, &l->head);
}

void list_push_front(list *l, list_node *n)
{
    insert_between(n, &l->head, l->head.next);
}

void list_remove(list_node *n)
{
    n->prev->next = n->next;
    n->next->prev = n->prev;
    n->prev = nullptr;
    n->next = nullptr;
}
