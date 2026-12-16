#include "monitor.h"

#include "hal.h"

#include <stdio.h>

int monitor_run(const monitor_cfg *cfg, monitor_report *rep)
{
    /* TODO(3): read cfg->samples samples from cfg->channel with hal_read_sample.
       Retry a failed read up to cfg->max_retries more times. A sample that never reads is counted
       in rep->failed. Keep ok, min, max, and sum (long long) of the good samples.
       alarm is true when the sum is greater than alarm_threshold * ok (use long long).
       Return MON_ERR_INVALID for a null pointer or zero samples, MON_ERR_NO_DATA when ok is 0,
       else MON_OK. */
    (void)cfg;
    (void)rep;
    return MON_ERR_INVALID;
}

int monitor_format_report(const monitor_report *rep, sink_fn sink, void *ctx)
{
    /* TODO(4): send six lines to sink, one call each: "ok=3", "failed=1", "min=-2", "max=9",
       "avg=3.33" (two decimals; 0 when ok is 0), "alarm=yes" or "alarm=no".
       Stop at the first non-zero sink result and return it. Return 0 when all calls succeed. */
    (void)rep;
    (void)sink;
    (void)ctx;
    return 0;
}
