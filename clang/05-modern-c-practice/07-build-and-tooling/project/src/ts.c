#include "textstat/textstat.h"
#include "ts_internal.h"
#include "ts_version.h"

static int is_space(char c)
{
    return c == ' ' || c == '\t' || c == '\n' || c == '\r' || c == '\v' || c == '\f';
}

size_t scan_word_end(const char *data, size_t len, size_t start)
{
    size_t i = start;
    while (i < len && !is_space(data[i])) {
        i++;
    }
    return i;
}

ts_stats ts_count(const char *data, size_t len)
{
    ts_stats st = {.bytes = len};
    size_t i = 0;
    while (i < len) {
        if (data[i] == '\n') {
            st.lines++;
        }
        if (is_space(data[i])) {
            i++;
            continue;
        }
        st.words++;
        i = scan_word_end(data, len, i);
    }
    if (len > 0 && data[len - 1] != '\n') {
        st.lines++;
    }
    return st;
}

const char *ts_version(void)
{
    return TS_VERSION_STRING;
}
