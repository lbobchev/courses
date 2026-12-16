#ifndef NET_H
#define NET_H

#include <stddef.h>
#include <stdint.h>
#include <sys/types.h>

int net_listen(const char *host, const char *port, int backlog);
uint16_t net_local_port(int fd);
int net_peer_name(int fd, char *buf, size_t len);
ssize_t net_send_all(int fd, const void *buf, size_t len);

#endif
