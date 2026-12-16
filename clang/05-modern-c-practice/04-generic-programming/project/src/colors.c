#include "colors.h"

const char *color_name(enum color c)
{
    /* TODO(6): build a table of names from COLOR_LIST with an X-macro. "unknown" for a bad value. */
    (void)c;
    return "?";
}

uint32_t color_rgb(enum color c)
{
    /* TODO(6): build a table of rgb values from COLOR_LIST. 0 for a bad value. */
    (void)c;
    return 1;
}

bool color_from_name(const char *name, enum color *out)
{
    /* TODO(6): find the name in the table and store its enum value in *out. */
    (void)name;
    (void)out;
    return true;
}
