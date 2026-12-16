#ifndef COLORS_H
#define COLORS_H

#include <stdbool.h>
#include <stdint.h>

#define COLOR_LIST(X)                  \
    X(RED, "red", 0xFF0000)            \
    X(GREEN, "green", 0x00FF00)        \
    X(BLUE, "blue", 0x0000FF)          \
    X(YELLOW, "yellow", 0xFFFF00)

#define COLOR_ENUM_ENTRY(id, name, rgb) COLOR_##id,
enum color { COLOR_LIST(COLOR_ENUM_ENTRY) };
#undef COLOR_ENUM_ENTRY

/* TODO(6): define COLOR_COUNT from COLOR_LIST with an X-macro that adds 1 for each entry. */
#define COLOR_COUNT 0

const char *color_name(enum color c);
uint32_t color_rgb(enum color c);
bool color_from_name(const char *name, enum color *out);

#endif
