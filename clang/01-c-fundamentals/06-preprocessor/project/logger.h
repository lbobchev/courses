#ifndef LOGGER_H
#define LOGGER_H

#include <stdio.h>

/* TODO(1): Define the four levels as numbers: LOG_LEVEL_ERROR 0, LOG_LEVEL_WARN 1,
 * LOG_LEVEL_INFO 2, LOG_LEVEL_DEBUG 3. Then, if LOG_LEVEL is not defined,
 * define it as LOG_LEVEL_WARN. The build can set it with -DLOG_LEVEL=3. */
#define LOG_LEVEL_ERROR 0
#define LOG_LEVEL_WARN  0
#define LOG_LEVEL_INFO  0
#define LOG_LEVEL_DEBUG 0
#ifndef LOG_LEVEL
#define LOG_LEVEL 0
#endif

void log_set_stream(FILE *stream);

[[gnu::format(printf, 5, 6)]]
void log_write(int level, const char *file, int line, const char *func, const char *fmt, ...);

/* TODO(2): Define LOG_AT(level, fmt, ...) as a do { ... } while (0) block that calls
 *   log_write(level, __FILE__, __LINE__, __func__, "" fmt, args...)
 * only when (level) <= LOG_LEVEL. The call must accept zero extra arguments:
 * use __VA_OPT__(,) before __VA_ARGS__. Keep the if inside the macro so that disabled
 * levels do not evaluate their arguments. Then define LOG_ERROR, LOG_WARN, LOG_INFO and
 * LOG_DEBUG with the same (fmt, ...) shape; each calls LOG_AT with its level. */
#define LOG_AT(level, fmt, ...) ((void)0)
#define LOG_ERROR(fmt, ...) ((void)0)
#define LOG_WARN(fmt, ...)  ((void)0)
#define LOG_INFO(fmt, ...)  ((void)0)
#define LOG_DEBUG(fmt, ...) ((void)0)

#endif
