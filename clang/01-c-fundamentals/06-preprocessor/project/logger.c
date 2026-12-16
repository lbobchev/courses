#include "logger.h"

#include <stdarg.h>

static FILE *log_stream;

static const char *const LEVEL_NAMES[] = {"ERROR", "WARN", "INFO", "DEBUG"};

void log_set_stream(FILE *stream)
{
    log_stream = stream;
}

/* TODO(3): Write one line to log_stream (or stderr when it is nullptr):
 *   [LEVEL] file:line (func): message
 * Print the prefix with fprintf and LEVEL_NAMES[level], then the message with vfprintf
 * (use va_start and va_end), then a newline. */
void log_write(int level, const char *file, int line, const char *func, const char *fmt, ...)
{
    (void)level;
    (void)file;
    (void)line;
    (void)func;
    (void)fmt;
    (void)log_stream;
    (void)LEVEL_NAMES;
}
