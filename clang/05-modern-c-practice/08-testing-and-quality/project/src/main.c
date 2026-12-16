#include "monitor.h"

#include <stdio.h>
#include <stdlib.h>

static int print_line(void *ctx, const char *line)
{
    (void)ctx;
    return puts(line) < 0 ? -1 : 0;
}

int main(int argc, char **argv)
{
    monitor_cfg cfg = {.channel = 1, .samples = 10, .max_retries = 1, .alarm_threshold = 100};
    if (argc > 1) {
        cfg.samples = (size_t)strtoul(argv[1], nullptr, 10);
    }
    monitor_report rep;
    int rc = monitor_run(&cfg, &rep);
    if (rc != MON_OK) {
        fprintf(stderr, "monitor failed: %d\n", rc);
        return 1;
    }
    return monitor_format_report(&rep, print_line, nullptr) == 0 ? 0 : 1;
}
