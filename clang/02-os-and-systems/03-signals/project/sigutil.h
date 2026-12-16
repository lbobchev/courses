#ifndef SIGUTIL_H
#define SIGUTIL_H

#include <signal.h>
#include <stddef.h>

typedef void (*sig_handler_fn)(int);

[[nodiscard]] int sig_install(int signo, sig_handler_fn handler, int flags);
void sig_count_handler(int signo);
int sig_count(void);
int sig_last(void);
void sig_count_reset(void);
void sig_reap_handler(int signo);
int sig_reaped(void);
void sig_reaped_reset(void);
[[nodiscard]] int sig_block(int signo, sigset_t *old);
[[nodiscard]] int sig_restore(const sigset_t *old);
[[nodiscard]] int sig_wait_count(int signo, int count);
[[nodiscard]] int sig_write_str(int fd, const char *text);

#endif
