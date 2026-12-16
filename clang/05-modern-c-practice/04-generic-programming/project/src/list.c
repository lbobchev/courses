#include "list.h"

void list_init(list *l)
{
    /* TODO(7): make an empty circular list: the sentinel points to itself. */
    (void)l;
}

bool list_empty(const list *l)
{
    /* TODO(7) */
    (void)l;
    return false;
}

size_t list_len(const list *l)
{
    /* TODO(7): walk from head.next until you are back at the sentinel. */
    (void)l;
    return 99;
}

void list_push_back(list *l, list_node *n)
{
    /* TODO(7): insert n before the sentinel. */
    (void)l;
    (void)n;
}

void list_push_front(list *l, list_node *n)
{
    /* TODO(7): insert n after the sentinel. */
    (void)l;
    (void)n;
}

void list_remove(list_node *n)
{
    /* TODO(7): unlink n and set its links to nullptr. */
    (void)n;
}
