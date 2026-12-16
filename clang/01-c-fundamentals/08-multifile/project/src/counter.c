#include "counter.h"

#include "internal.h"

const char wc_version[] = "1.0.0";

static size_t call_count;

/* TODO(1): Set every field of *c to zero or false. */
void counts_init(counts *c)
{
    (void)c;
}

/* TODO(1): Add len bytes of data to the totals.
 *   bytes grows by len.
 *   lines grows by one for each '\n'.
 *   A word starts at a byte that is not white space when the previous byte was white space
 *   (or this is the first byte). Use wc_is_space and keep the state in c->in_word, so a word
 *   that is split between two calls is counted once.
 * Also add 1 to call_count for each call. Cast each byte to unsigned char. */
void counts_add(counts *c, const char *data, size_t len)
{
    (void)c;
    (void)data;
    (void)len;
    (void)call_count;
}

size_t counts_calls(void)
{
    return call_count;
}
