#include "counter.h"

#include "internal.h"

const char wc_version[] = "1.0.0";

static size_t call_count;

void counts_init(counts *c)
{
    *c = (counts){};
}

void counts_add(counts *c, const char *data, size_t len)
{
    call_count++;
    for (size_t i = 0; i < len; i++) {
        unsigned char ch = (unsigned char)data[i];
        if (ch == '\n') {
            c->lines++;
        }
        if (wc_is_space(ch)) {
            c->in_word = false;
        } else if (!c->in_word) {
            c->in_word = true;
            c->words++;
        }
    }
    c->bytes += len;
}

size_t counts_calls(void)
{
    return call_count;
}
