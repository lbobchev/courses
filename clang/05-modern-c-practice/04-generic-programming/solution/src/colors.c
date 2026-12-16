#include "colors.h"

#include <string.h>

#define COLOR_NAME_ENTRY(id, name, rgb) [COLOR_##id] = name,
#define COLOR_RGB_ENTRY(id, name, rgb) [COLOR_##id] = rgb,

static const char *const names[] = {COLOR_LIST(COLOR_NAME_ENTRY)};
static const uint32_t rgbs[] = {COLOR_LIST(COLOR_RGB_ENTRY)};

const char *color_name(enum color c)
{
    return (unsigned)c < COLOR_COUNT ? names[c] : "unknown";
}

uint32_t color_rgb(enum color c)
{
    return (unsigned)c < COLOR_COUNT ? rgbs[c] : 0;
}

bool color_from_name(const char *name, enum color *out)
{
    for (int i = 0; i < COLOR_COUNT; i++) {
        if (strcmp(names[i], name) == 0) {
            *out = (enum color)i;
            return true;
        }
    }
    return false;
}
