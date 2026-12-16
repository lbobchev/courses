#ifndef COUNTER_H
#define COUNTER_H

unsigned long counter_mutex_run(unsigned nthreads, unsigned iters);
unsigned long counter_atomic_run(unsigned nthreads, unsigned iters);

struct config {
    int value;
};

const struct config *config_get(void);
unsigned config_init_count(void);

unsigned tl_next(void);

#endif
