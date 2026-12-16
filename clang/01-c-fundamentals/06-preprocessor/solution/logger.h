#ifndef LOGGER_H
#define LOGGER_H

#include <stdio.h>

#define LOG_LEVEL_ERROR 0
#define LOG_LEVEL_WARN  1
#define LOG_LEVEL_INFO  2
#define LOG_LEVEL_DEBUG 3

#ifndef LOG_LEVEL
#define LOG_LEVEL LOG_LEVEL_WARN
#endif

void log_set_stream(FILE *stream);

[[gnu::format(printf, 5, 6)]]
void log_write(int level, const char *file, int line, const char *func, const char *fmt, ...);

#define LOG_AT(level, fmt, ...)                                                          \
    do {                                                                                 \
        if ((level) <= LOG_LEVEL) {                                                      \
            log_write((level), __FILE__, __LINE__, __func__, "" fmt __VA_OPT__(,) __VA_ARGS__); \
        }                                                                                \
    } while (0)

#define LOG_ERROR(fmt, ...) LOG_AT(LOG_LEVEL_ERROR, fmt __VA_OPT__(,) __VA_ARGS__)
#define LOG_WARN(fmt, ...)  LOG_AT(LOG_LEVEL_WARN, fmt __VA_OPT__(,) __VA_ARGS__)
#define LOG_INFO(fmt, ...)  LOG_AT(LOG_LEVEL_INFO, fmt __VA_OPT__(,) __VA_ARGS__)
#define LOG_DEBUG(fmt, ...) LOG_AT(LOG_LEVEL_DEBUG, fmt __VA_OPT__(,) __VA_ARGS__)

#endif
