#include "net.h"

#include <errno.h>
#include <netdb.h>
#include <poll.h>
#include <stdio.h>
#include <string.h>
#include <sys/socket.h>
#include <unistd.h>

[[maybe_unused]] constexpr size_t ECHO_CHUNK = 4096;

[[maybe_unused]] static int resolve(const char *host, const char *port, int family, int flags,
                                    struct addrinfo **res)
{
    struct addrinfo hints = { .ai_family = family, .ai_socktype = SOCK_STREAM, .ai_flags = flags };
    return getaddrinfo(host, port, &hints, res);
}

int net_listen(const char *host, const char *port, int backlog)
{
    // TODO(2): resolve with resolve(): AI_PASSIVE; host == nullptr means "any address":
    //   try AF_INET6 first (dual stack), then AF_INET. A host name uses AF_UNSPEC.
    // On a getaddrinfo error print gai_strerror(rc) to stderr, set errno = EINVAL, return -1.
    // For each result: socket(); SO_REUSEADDR; for AF_INET6 set IPV6_V6ONLY to 0; bind(); listen(backlog).
    // On failure close the socket and try the next one. Always freeaddrinfo(). Return the fd or -1 with errno set.
    (void)host;
    (void)port;
    (void)backlog;
    return -1;
}

int net_connect(const char *host, const char *port)
{
    // TODO(3): getaddrinfo with AF_UNSPEC and SOCK_STREAM. Try each result with socket() + connect().
    // Close failed sockets. Free the list. Return the connected fd, or -1 with the last errno.
    (void)host;
    (void)port;
    return -1;
}

uint16_t net_local_port(int fd)
{
    // TODO(4): getsockname() into a struct sockaddr_storage. For AF_INET read sin_port,
    // for AF_INET6 read sin6_port. Convert with ntohs(). Return 0 on any error.
    (void)fd;
    return 0;
}

int net_peer_name(int fd, char *buf, size_t len)
{
    // TODO(4): getpeername() + getnameinfo() with NI_NUMERICHOST | NI_NUMERICSERV.
    // Write "host:port", or "[host]:port" when host contains ':'. Return 0, or -1 when it does not fit.
    (void)fd;
    (void)buf;
    (void)len;
    return -1;
}

ssize_t net_send_all(int fd, const void *buf, size_t len)
{
    // TODO(1): loop until len bytes are sent. Use send(..., MSG_NOSIGNAL). Retry on EINTR. Return -1 on error.
    (void)fd;
    (void)buf;
    (void)len;
    return -1;
}

ssize_t net_recv_all(int fd, void *buf, size_t len)
{
    // TODO(1): loop until len bytes are read or the peer closes (recv returns 0).
    // Retry on EINTR. Return the number of bytes read, or -1 on error.
    (void)fd;
    (void)buf;
    (void)len;
    return -1;
}

ssize_t net_echo_exchange(int fd, const char *msg, size_t len, char *out)
{
    // TODO(6): send msg and read the echo into out at the same time, so that a large message cannot deadlock.
    // Loop with poll(): ask for POLLIN, and for POLLOUT while bytes remain to send.
    // Use send(MSG_DONTWAIT | MSG_NOSIGNAL) and recv(MSG_DONTWAIT). Ignore EAGAIN and EINTR.
    // Stop when len bytes came back or the peer closed. Return the bytes received, or -1.
    (void)fd;
    (void)msg;
    (void)len;
    (void)out;
    return -1;
}

int net_serve_echo(int fd)
{
    // TODO(5): read up to ECHO_CHUNK bytes with recv() and send them back with net_send_all().
    // Return 0 when the peer closes, -1 on error. Retry recv on EINTR.
    (void)fd;
    return -1;
}
