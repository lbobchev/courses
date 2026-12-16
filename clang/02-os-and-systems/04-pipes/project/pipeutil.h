#ifndef PIPEUTIL_H
#define PIPEUTIL_H

#include <stddef.h>
#include <sys/types.h>

[[nodiscard]] int pp_read_all(int fd, char *buf, size_t size, size_t *len);
[[nodiscard]] int pp_capture(char *const argv[], char *buf, size_t size, size_t *len, int *wait_status);
[[nodiscard]] int pp_pipeline(char *const left[], char *const right[], char *buf, size_t size,
                              size_t *len, int *left_status, int *right_status);
[[nodiscard]] ssize_t pp_pingpong(const char *message, char *reply, size_t size);
[[nodiscard]] int pp_capacity(size_t *capacity);
[[nodiscard]] int pp_write_closed(void);

#endif
