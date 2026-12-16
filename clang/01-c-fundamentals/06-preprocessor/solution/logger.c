#include "logger.h"

#include <stdarg.h>

static FILE *log_stream;

static const char *const LEVEL_NAMES[] = {"ERROR", "WARN", "INFO", "DEBUG"};

void log_set_stream(FILE *stream)
{
    log_stream = stream;
}

void log_write(int level, const char *file, int line, const char *func, const char *fmt, ...)
{
    FILE *out = log_stream != nullptr ? log_stream : stderr;
    fprintf(out, "[%s] %s:%d (%s): ", LEVEL_NAMES[level], file, line, func);

    va_list args;
    va_start(args, fmt);
    vfprintf(out, fmt, args);
    va_end(args);

    fputc('\n', out);
}
