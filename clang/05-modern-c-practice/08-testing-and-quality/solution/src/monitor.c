#include "monitor.h"

#include "hal.h"

#include <stdio.h>

int monitor_run(const monitor_cfg *cfg, monitor_report *rep)
{
    if (cfg == nullptr || rep == nullptr || cfg->samples == 0) {
        return MON_ERR_INVALID;
    }
    *rep = (monitor_report){};
    for (size_t i = 0; i < cfg->samples; i++) {
        int value = 0;
        bool got = false;
        for (unsigned attempt = 0; attempt <= cfg->max_retries && !got; attempt++) {
            got = hal_read_sample(cfg->channel, &value) == 0;
        }
        if (!got) {
            rep->failed++;
            continue;
        }
        if (rep->ok == 0 || value < rep->min) {
            rep->min = value;
        }
        if (rep->ok == 0 || value > rep->max) {
            rep->max = value;
        }
        rep->sum += value;
        rep->ok++;
    }
    if (rep->ok == 0) {
        return MON_ERR_NO_DATA;
    }
    rep->alarm = rep->sum > (long long)cfg->alarm_threshold * (long long)rep->ok;
    return MON_OK;
}

#define EMIT(...)                                  \
    do {                                           \
        snprintf(line, sizeof line, __VA_ARGS__);  \
        int rc_ = sink(ctx, line);                 \
        if (rc_ != 0) {                            \
            return rc_;                            \
        }                                          \
    } while (0)

int monitor_format_report(const monitor_report *rep, sink_fn sink, void *ctx)
{
    char line[64];
    double avg = rep->ok == 0 ? 0.0 : (double)rep->sum / (double)rep->ok;
    EMIT("ok=%zu", rep->ok);
    EMIT("failed=%zu", rep->failed);
    EMIT("min=%d", rep->min);
    EMIT("max=%d", rep->max);
    EMIT("avg=%.2f", avg);
    EMIT("alarm=%s", rep->alarm ? "yes" : "no");
    return 0;
}
