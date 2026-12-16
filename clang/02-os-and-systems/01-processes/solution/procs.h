#ifndef PROCS_H
#define PROCS_H

#include <stdbool.h>
#include <stddef.h>

typedef struct {
    bool exited;
    int exit_code;
    bool signaled;
    int term_signal;
} proc_status;

void proc_decode(int wait_status, proc_status *out);
[[nodiscard]] int proc_run_fork(char *const argv[], proc_status *out);
[[nodiscard]] int proc_run_spawn(char *const argv[], proc_status *out);
size_t proc_describe(const proc_status *status, char *buf, size_t size);

#endif
