#ifndef MONITOR_H
#define MONITOR_H

#include <stdbool.h>
#include <stddef.h>

typedef struct monitor_cfg {
    int channel;
    size_t samples;
    unsigned max_retries;
    int alarm_threshold;
} monitor_cfg;

typedef struct monitor_report {
    size_t ok;
    size_t failed;
    int min;
    int max;
    long long sum;
    bool alarm;
} monitor_report;

enum {
    MON_OK = 0,
    MON_ERR_NO_DATA = -1,
    MON_ERR_INVALID = -2
};

typedef int (*sink_fn)(void *ctx, const char *line);

int monitor_run(const monitor_cfg *cfg, monitor_report *rep);
int monitor_format_report(const monitor_report *rep, sink_fn sink, void *ctx);

#endif
