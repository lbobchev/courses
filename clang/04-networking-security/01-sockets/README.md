# TCP Sockets in C: IPv4, IPv6, and a Robust Echo Server

> **Level:** Intermediate · **Time:** 5-6 hours · **Tested with:** ISO C23 (`-std=c23`) on Linux, GCC 14.2 and glibc 2.41 (POSIX.1-2008 socket API)

## What you will build

A small network library (`net.c`) and two programs that use it: an echo server and an echo client. The library resolves names with `getaddrinfo`, so it works with IPv4 and IPv6 and with dual-stack sockets. It sends and receives whole buffers in spite of partial transfers and signals. It finds out the address of a peer and exchanges large messages without a deadlock. The tests start real servers on the local loopback address and talk to them.

## What you will learn

- Explain what a TCP socket is and why TCP is a byte stream, not a message stream.
- Write a server with `socket`, `bind`, `listen`, and `accept` through `getaddrinfo`, and a client with `connect`.
- Write `send` and `recv` loops that handle partial transfers, `EINTR`, end of file, and a closed peer.
- Support IPv4, IPv6, and dual-stack in one program.
- Avoid a deadlock when both sides send a large amount of data.
- Test network code on one computer without Internet access.

## Before you start

### Prerequisites (skills)

- You can write C functions with pointers, `struct`, and error handling by return code.
- You know what a file descriptor is (a small integer that stands for an open file).
- You can use `fork` and `wait` in simple form (the tests use them).
- You can use a shell and read `man` pages.

### Setup

You need `gcc` 14 or newer (or `clang` 19 or newer), `make`, a POSIX shell, `python3` (the test checks for an IPv6 loopback with it), and Linux. No Internet is needed. The tests use `127.0.0.1` and `::1` only.

1. Open a terminal and go to the project folder.

   ```
   cd project
   make test      # builds and runs the unit tests and the end-to-end tests; fails until the tasks are done
   make           # builds ./echo_server and ./echo_client
   make asan
   make clean
   ```

2. To try the programs by hand, open two terminals.

   In terminal 1, start the server. It binds to loopback, port 8080.

   ```
   ./echo_server 127.0.0.1 8080
   ```

   In terminal 2, run the client. It prints `Echo: hi`.

   ```
   ./echo_client 127.0.0.1 8080 hi
   ```

The finished code is in `solution/`. The Makefile uses `-D_GNU_SOURCE` because `-std=c23` hides POSIX and Linux names (`getaddrinfo`, `MSG_NOSIGNAL`, `poll`) from the system headers unless you ask for them (section 11).

## 1. What a socket is

1. A socket is an endpoint of communication. In Unix it is a file descriptor, so `close`, `read`, and `write` work on it. The socket calls add address handling and connection setup.
2. A TCP connection is identified by four values: local address, local port, remote address, remote port. A port is a 16-bit number. One listening socket can serve many connections. Each accepted connection has its own file descriptor.
3. The socket type chooses the service. `SOCK_STREAM` is TCP: a reliable, ordered byte stream between two endpoints. `SOCK_DGRAM` is UDP: independent datagrams that can be lost, repeated, or reordered.
4. The address family chooses the address format: `AF_INET` (IPv4), `AF_INET6` (IPv6), `AF_UNIX` (local sockets with file-system names).
5. The call order of a TCP server is `socket`, `bind`, `listen`, then `accept` in a loop. A client calls `socket` and `connect`.

```
Server                         Client
socket()
bind()
listen()
accept()  <--- connect ---     socket()
                               connect()
recv()    <--- send ---------  send()
send()    ---- recv ---------> recv()
close()                        close()
```

6. `listen` makes the socket passive. The kernel then completes the three-way handshake for incoming connections and queues them. `accept` takes one from the queue and returns a new file descriptor for it.
7. A listening socket and an accepted socket are different file descriptors with different jobs. Close the accepted one when you finish with a client. Keep the listening one.

Source: Linux man pages (checked: `listen(2)`: the backlog queue holds established connections that wait for `accept`) https://man7.org/linux/man-pages/man2/listen.2.html . The call order was run in the module tests.

## 2. TCP is a stream, not messages

1. TCP does not keep message boundaries. If you call `send` twice with 10 bytes each, the receiver can get 20 bytes in one `recv`, or 5 and 15, or 1 byte at a time.
2. `recv` returns what is available, up to the size that you asked for. Without the flag `MSG_WAITALL`, it does not wait for the full amount. With `MSG_WAITALL`, it can still return less when a signal arrives or the peer closes.
3. `send` on a blocking stream socket can also return less than you asked (for example after a signal). Always check the return value and loop.
4. `recv` returns 0 when the peer did an orderly shutdown (end of file). It returns -1 with `errno` set on an error.
5. Applications therefore need framing: a rule that says where a message ends. Choices: a fixed size, a length prefix (4 bytes in network byte order, then the data), a delimiter (a newline in HTTP header lines), or close the connection at the end.
6. A length prefix must be checked against a maximum before you allocate or read. Otherwise a peer can ask for 4 GiB.

```c
ssize_t net_send_all(int fd, const void *buf, size_t len)
{
    size_t sent = 0;
    while (sent < len) {
        ssize_t n = send(fd, (const char *)buf + sent, len - sent, MSG_NOSIGNAL);
        if (n < 0) {
            if (errno == EINTR)
                continue;
            return -1;
        }
        sent += (size_t)n;
    }
    return (ssize_t)sent;
}
```

7. The receive loop is the same with `recv`, plus the check `if (n == 0) break;` for end of file. It returns the number of bytes read, which can be smaller than `len`. The caller must check for it.
8. Compare with `fread` and `fwrite`: the stdio layer also returns short counts at end of file. A socket has no stdio buffer unless you add one with `fdopen`. Do not mix stdio and `recv` on one descriptor without care.

Source: https://man7.org/linux/man-pages/man2/recv.2.html (checked: return value 0 is an orderly shutdown on stream sockets, short reads, `MSG_WAITALL` can return less, `EINTR`). https://man7.org/linux/man-pages/man2/send.2.html (checked: return value is the number of bytes sent, `MSG_NOSIGNAL`, `MSG_DONTWAIT`, `EINTR`, `EAGAIN`, `EWOULDBLOCK`; the page does not state partial sends on stream sockets explicitly). The short-count behavior was tested with a 1 MiB transfer over a socket pair.

## 3. Addresses and byte order

1. Network byte order is big-endian. Host order is little-endian on x86 and on most ARM systems. Convert 16-bit and 32-bit values with `htons`, `htonl`, `ntohs`, `ntohl` (header `<arpa/inet.h>`).
2. The generic address type is `struct sockaddr`. Real addresses are `struct sockaddr_in` (IPv4: family, port, 4-byte address) and `struct sockaddr_in6` (IPv6: family, port, flow info, 16-byte address, scope id). Both are cast to `struct sockaddr *` in calls.
3. `struct sockaddr_storage` is big enough for any address. Use it for an address that you receive (`accept`, `getsockname`, `getpeername`) when you do not know the family.
4. The length goes with the pointer: `socklen_t`. In calls like `accept` and `getsockname`, it is an in-out parameter. Set it to the buffer size before the call.
5. IPv4 addresses are written `127.0.0.1`. IPv6 addresses are written with colons: `::1` is the loopback address, `::` is the wildcard. In a text form with a port, IPv6 needs brackets: `[::1]:8080`.
6. IPv4-mapped IPv6 addresses (`::ffff:127.0.0.1`) show an IPv4 peer on an IPv6 socket.
7. Convert text and binary forms with `inet_pton` and `inet_ntop`. Better, use `getaddrinfo` and `getnameinfo`, which also handle names and both families.
8. Do not use `inet_addr`, `inet_aton`, or `gethostbyname` in new code. They are old, IPv4 only, or not thread-safe.
9. Always zero a `sockaddr` before you fill it (`= {0}` or `= {}` in C23), because padding bytes must not carry stack garbage.

Source: https://man7.org/linux/man-pages/man3/byteorder.3.html (checked: `htonl`, `htons`, `ntohl`, `ntohs`, header `<arpa/inet.h>`, network order is most significant byte first). https://man7.org/linux/man-pages/man7/ipv6.7.html (checked: IPv4-mapped notation `::FFFF:<IPv4 address>`; IPv4 and IPv6 share the port space; the kernel maps an IPv4 source address to IPv6 form on an IPv6 socket). The bracket form and the other items: practice (NOT fetched).

## 4. `getaddrinfo`: one code path for IPv4 and IPv6

1. `getaddrinfo(node, service, hints, &res)` turns a host name or an address string and a service name or port number into a linked list of `struct addrinfo`. Each entry has a family, a socket type, a protocol, and a ready-to-use `sockaddr`.
2. `hints.ai_family`: `AF_UNSPEC` for both families, or one family. `hints.ai_socktype = SOCK_STREAM` for TCP. Set the unused fields to zero.
3. `AI_PASSIVE` with `node == NULL` gives the wildcard address (`0.0.0.0` or `::`) for a server. Without `AI_PASSIVE`, `node == NULL` gives the loopback address. If `node` is not NULL, `AI_PASSIVE` is ignored.
4. `AI_NUMERICHOST` means the node must be a numeric address: no name lookup. Use it when you must never wait for DNS. `AI_ADDRCONFIG` returns an IPv4 result only if the host has an IPv4 address (loopback does not count), and the same for IPv6.
5. The C library sorts the list (RFC 3484 rules, changeable with `/etc/gai.conf`). Try the entries in order: `socket`, then `bind` or `connect`. If a step fails, close the socket and try the next one. On success, stop. Free the list with `freeaddrinfo`.
6. On failure `getaddrinfo` returns a non-zero code. It is not an `errno` value. Convert it with `gai_strerror`.
7. The call can block (DNS). Do not call it in a time-critical loop without a plan. Use `getaddrinfo_a` or a thread when you need asynchronous resolution.
8. The numeric form of an address comes back with `getnameinfo` and the flags `NI_NUMERICHOST | NI_NUMERICSERV`. Without them it can do a reverse DNS lookup, which is slow and can be forged.

```c
struct addrinfo hints = { .ai_family = AF_UNSPEC, .ai_socktype = SOCK_STREAM };
struct addrinfo *res = nullptr;
int rc = getaddrinfo(host, port, &hints, &res);
if (rc != 0) {
    fprintf(stderr, "getaddrinfo: %s\n", gai_strerror(rc));
    return -1;
}
int fd = -1;
for (const struct addrinfo *ai = res; ai; ai = ai->ai_next) {
    fd = socket(ai->ai_family, ai->ai_socktype, ai->ai_protocol);
    if (fd < 0)
        continue;
    if (connect(fd, ai->ai_addr, ai->ai_addrlen) == 0)
        break;
    close(fd);
    fd = -1;
}
freeaddrinfo(res);
```

9. A client that connects to a name such as `localhost` can get `::1` first and `127.0.0.1` second. If the server listens on IPv4 only, the first attempt is refused and the second works. The loop above handles it. A loop that tries only the first entry does not.

Source: https://man7.org/linux/man-pages/man3/getaddrinfo.3.html (checked: signature, hints, `AI_PASSIVE` with NULL node, `AI_NUMERICHOST`, `AI_ADDRCONFIG`, the loop pattern, `freeaddrinfo`, `gai_strerror`, sorting by RFC 3484 rules and `/etc/gai.conf`). The order of the `localhost` results (`::1` before `127.0.0.1`) was seen on this computer.

## 5. IPv6 and dual-stack servers

1. An IPv6 socket with the option `IPV6_V6ONLY` set to 0 accepts IPv6 and IPv4 connections on the same port (dual stack). IPv4 clients appear with IPv4-mapped addresses.
2. The default value of `IPV6_V6ONLY` depends on the system (`/proc/sys/net/ipv6/bindv6only`, 0 on this computer). Set the option on purpose, before `bind`.
3. IPv4 and IPv6 share the port space on the same host. The same port cannot be used by two separate sockets for the two families when one of them is dual-stack.
4. In `net_listen`, a NULL host means "any address". The code asks for `AF_INET6` first, sets `IPV6_V6ONLY` to 0, and falls back to `AF_INET` if the system has no IPv6.
5. A named host (`127.0.0.1`, `::1`, `localhost`) uses `AF_UNSPEC` and the first entry that binds.
6. `getsockname` returns the local address of a socket. After `bind` to port 0, it tells you which port the kernel chose. The tests use this. They never need a fixed port, so they cannot collide with other programs.
7. `getpeername` returns the remote address. A dual-stack server sees a peer such as `[::ffff:127.0.0.1]:51234` for an IPv4 client. It is the same host in another notation.
8. Bind a service to the loopback address (`127.0.0.1` or `::1`) while you develop. Bind to the wildcard only when the service must be reachable from other hosts. A loopback-only server cannot be attacked from the network.

```c
int off = 0;
setsockopt(fd, IPPROTO_IPV6, IPV6_V6ONLY, &off, sizeof off);
```

Source: https://man7.org/linux/man-pages/man7/ipv6.7.html (checked: IPv4-mapped addresses, shared port space; the page does not describe `IPV6_V6ONLY` or `bindv6only`). Dual-stack behavior was tested: a server started with host `-` answered `127.0.0.1` and `::1` clients (`bindv6only` is 0 on this computer).

## 6. Server details: `bind`, `listen`, `accept`

1. `SO_REUSEADDR` before `bind` lets a restarted server bind its port while old connections of the previous run are still in the TIME_WAIT state. Without it, `bind` fails with `EADDRINUSE` for about a minute after a restart. On Linux the option does not allow two active listeners on the same port. (On Linux, both sockets must set it for the relaxed rule.)
2. The `backlog` argument of `listen` is the length of the queue of established connections that wait for `accept`. A larger value than `/proc/sys/net/core/somaxconn` is silently reduced (default 4096 since Linux 5.4). If the queue is full, new connections can be refused or delayed.
3. Handle `accept` errors: `EINTR` (retry), `ECONNABORTED` (the client left, continue), `EMFILE` and `ENFILE` (out of file descriptors: back off, do not spin).
4. Pass `nullptr` for the address arguments of `accept` when you do not need the peer. Use `getpeername` later if you want it.
5. A sequential server (one client at a time, as in this module) is simple. A slow client blocks the others. The usual fixes are `fork`, threads, or an event loop (`poll`, `epoll`).
6. Ignore `SIGPIPE`, or send with `MSG_NOSIGNAL`. By default a write to a socket whose peer closed raises `SIGPIPE`, and the process dies.
7. Print or log the peer and the result of each connection. A server that fails quietly is hard to debug.
8. Set `SOCK_CLOEXEC` (`accept4`, or `socket(type | SOCK_CLOEXEC)`) when the program starts other programs. Otherwise the child keeps the sockets open. This module does not exec.

Source: https://man7.org/linux/man-pages/man7/socket.7.html (checked: `SO_REUSEADDR` semantics on Linux, both sockets must set it, `SO_RCVTIMEO`, `SO_LINGER`). https://man7.org/linux/man-pages/man2/listen.2.html (checked: backlog meaning, `somaxconn` cap, default 4096 since Linux 5.4, refusal when the queue is full). TIME_WAIT behavior, `accept` error list, and `SOCK_CLOEXEC`: practice (NOT fetched).

## 7. Client details: `connect` and errors

1. `connect` blocks until the handshake completes or fails. Typical errors: `ECONNREFUSED` (nothing listens on that port), `ETIMEDOUT` (no answer), `ENETUNREACH`, `EHOSTUNREACH`.
2. A blocking `connect` to an unreachable host can take minutes. For a limit, use a non-blocking socket with `poll`, or `SO_SNDTIMEO` (Linux applies it to `connect`).
3. After a connection is closed by the peer, the first `send` can still succeed (the data goes into the buffer). The next `send` fails with `EPIPE` (or `ECONNRESET`). Do not rely on one `send` to detect a closed peer.
4. `shutdown(fd, SHUT_WR)` closes only the sending direction (a "half-close"). The peer reads end of file but can still send. Use it to say "I am done sending" while you wait for the reply. `close` releases the descriptor. When it is the last reference, `close` closes both directions.
5. `SO_RCVTIMEO` and `SO_SNDTIMEO` set time limits for blocking calls. They do not apply to `poll`. If a call times out after it moved some data, it returns the count. If it moved nothing, it fails with `EAGAIN`/`EWOULDBLOCK`.
6. `SO_KEEPALIVE` enables TCP keep-alive probes for idle connections. Use it for long-lived connections that are often idle.
7. The `errno` value is valid only right after a failed call. Save it before you call another function (for example `close` or `freeaddrinfo`), because that function can change it. The code in `net_listen` and `net_connect` saves `errno` for this reason.

Source: https://man7.org/linux/man-pages/man2/shutdown.2.html (checked: `SHUT_RD`, `SHUT_WR`, `SHUT_RDWR`; the page does not discuss half-close or `close`). https://man7.org/linux/man-pages/man7/socket.7.html (checked: `SO_RCVTIMEO`, `SO_SNDTIMEO`, `SO_KEEPALIVE`). The refused-connection result (`ECONNREFUSED` after the listener closed) was tested. Other errors: practice (NOT fetched).

## 8. The echo deadlock and `poll`

1. A simple client does `send` of the whole message, then `recv`. A simple server does `recv`, then `send` of the same bytes. For small messages this works.
2. For a large message it can stop. The client blocks in `send` because the server's receive buffer is full. The server blocks in `send` of the echo because the client's receive buffer is full, and the client does not read. Each side waits for the other: a deadlock.
3. The fix is to send and receive in the same loop. `poll` tells which direction is ready. Ask for `POLLIN` always, and for `POLLOUT` only while you still have data to send. Use `MSG_DONTWAIT` on the calls so that one call never blocks.
4. `poll(&pfd, 1, -1)` waits without a time limit. Use a limit in real programs and handle the timeout.
5. After `poll` reports `POLLIN`, `recv` returning 0 means end of file. `POLLHUP` and `POLLERR` also lead to a `recv` that returns 0 or an error. Handle them through `recv` and not through the flag alone.
6. The test sends 300000 bytes and 100000 bytes through the echo server. A plain send-then-receive client can deadlock for such sizes, depending on the socket buffer sizes (this was not run here). The `poll` version does not depend on them.

```c
struct pollfd pfd = { .fd = fd, .events = POLLIN };
if (sent < len)
    pfd.events |= POLLOUT;
poll(&pfd, 1, -1);
if ((pfd.revents & POLLOUT) && sent < len) {
    ssize_t n = send(fd, msg + sent, len - sent, MSG_DONTWAIT | MSG_NOSIGNAL);
    if (n > 0)
        sent += (size_t)n;
}
```

Source: https://man7.org/linux/man-pages/man2/send.2.html and https://man7.org/linux/man-pages/man2/recv.2.html (checked: `MSG_DONTWAIT` applies to one call and fails with `EAGAIN` or `EWOULDBLOCK`). The deadlock explanation: practice. The poll loop was tested with 300000 bytes.

## 9. Security notes for network code

1. All data from the network is untrusted. Check lengths before you copy. Never use a length from the peer as an array index or as an allocation size without an upper limit.
2. Never write `recv` data into a buffer of the same size and then use it as a C string. `recv` does not add a terminating NUL. If you add the NUL yourself (`buf[n] = '\0'`), read at most `sizeof(buf) - 1` bytes. A length-aware API (pass `buf` and `n`) avoids the problem.
3. Do not log raw peer data with `printf("%s")`. A peer can send control characters, or a `%` sequence if you pass it as the format string. Use `printf("%s", data)` with a fixed format, or escape the data.
4. A server must limit resources: the number of clients, the idle time, the size of a message, the size of the queue. Otherwise one client can use all memory or all descriptors (a denial of service).
5. Bind to loopback unless the service must be public. Use a firewall for the rest.
6. TCP gives no encryption and no authentication. Use TLS for data that you must protect (a TLS library; not covered here).
7. `SO_REUSEADDR` does not allow another user to steal a port on Linux for the same address, but `SO_REUSEPORT` has its own rules. Read the man page before you use it.

Source: practice. CWE-120 (buffer copy without checking size of input), https://cwe.mitre.org/data/definitions/120.html (NOT fetched). CWE-400 (uncontrolled resource consumption), https://cwe.mitre.org/data/definitions/400.html (NOT fetched).

## 10. Testing network code without the Internet

1. Use the loopback addresses. Bind to port 0. Ask the kernel for the chosen port with `getsockname`. Tests then never fail because a port is in use.
2. Run the server in the background (`&`). Wait for a line such as `listening on port N` in its log. A fixed `sleep` is slow and still fragile. Always kill the server at the end (`trap ... EXIT` in a shell script).
3. Use `socketpair(AF_UNIX, SOCK_STREAM, 0, sv)` for tests of the send and receive loops. It gives two connected sockets without any address.
4. Use `fork` to run the other side of a conversation in the same test. The child ends with `_exit`.
5. Guard a test with `alarm(60)` or `timeout 90`. A network bug often shows up as a hang. A hang must fail the test and not freeze the build.
6. Test the error paths: a refused connection (listen, read the port, close, connect), a peer that closes early, a bad port string, a write to a closed peer (`EPIPE`, with no `SIGPIPE`).
7. Test large transfers with a pattern that depends on the position (not all zeros), so that a duplicated or lost chunk is found.
8. Run IPv6 tests only if the host has `::1`. The test script checks it and prints SKIP.
9. Do not test against real hosts on the Internet. Tests must be repeatable and offline.

Source: practice; the tests of this module use points 1 to 8.

## 11. C23 and feature-test macros

1. With `-std=c23` (a strict ISO mode), glibc declares only the ISO C names unless you define a feature-test macro. `getaddrinfo`, `struct addrinfo`, `poll`, `MSG_NOSIGNAL`, `alarm`, and `fork` need `_POSIX_C_SOURCE` (for example `200809L`) or `_GNU_SOURCE`. The Makefile passes `-D_GNU_SOURCE`.
2. Without it, GCC reports `unknown type name 'struct addrinfo'` or an implicit declaration. The fix is the macro, not a changed code. Define it before the first `#include`, or on the command line.
3. `-std=gnu23` turns the GNU extensions on without a macro. The course uses the strict mode with a macro, so that you see what you depend on.
4. C23 features used: `constexpr` constants, `nullptr`, designated initializers with the empty initializer `= {}`, `[[maybe_unused]]` in the starter code, `bool`. Network code needs no other change in C23.
5. Declare variables where you use them. Do not declare a `char buf[BUFSZ]` that you only need in one branch at the top of `main`.
6. Use `size_t` for sizes and `ssize_t` for functions that return a size or -1. Keep casts between the two visible and checked.

Source: https://en.cppreference.com/w/c/language/struct_initialization (checked: C23 allows `= {}`). Feature-test-macro behavior with `-std=c23`: run on this computer with GCC 14.2 (the module compiles with the macro). `man 7 feature_test_macros` (NOT fetched).

## Coming from another language

- Java: `ServerSocket` and `Socket` hide the address structures. In C you also handle `sockaddr`, byte order, and partial transfers.
- Python: `socket.create_server` and `socket.create_connection` do the `getaddrinfo` loops of this module for you. `sendall` is `net_send_all`.
- JavaScript (Node.js): `net.createServer` is event-driven. A blocking C server handles one client at a time unless you add `fork`, threads, or `epoll`.

## Project tasks

1. **Send and receive loops.** Goal: implement `net_send_all` and `net_recv_all`. Hint: loop, retry on `EINTR`, use `MSG_NOSIGNAL`, stop at end of file. Tests: a 1 MiB transfer over a socket pair, a short read at end of file, and a write to a closed peer gives `-1` with `EPIPE` and no signal.
2. **Listen.** Goal: implement `net_listen` with `getaddrinfo`, `SO_REUSEADDR`, `IPV6_V6ONLY`, `bind`, `listen`. Tests: port 0 works, a bad port string gives `-1`, a NULL host gives a dual-stack listener that accepts `127.0.0.1` and `::1`.
3. **Connect.** Goal: implement `net_connect` with the loop over all results. Tests: connect works, a closed port gives `-1` with `ECONNREFUSED`, `localhost` works.
4. **Addresses.** Goal: implement `net_local_port` and `net_peer_name`. Tests: the port matches, the peer string is `127.0.0.1:port` or `[::1]:port`, a too small buffer gives `-1`, a bad descriptor gives `0` or `-1`.
5. **Echo service.** Goal: implement `net_serve_echo`. Tests: a child process echoes 11 bytes and 300000 bytes and ends with exit code 0.
6. **Exchange.** Goal: implement `net_echo_exchange` with `poll`. Tests: 300000 bytes and 100000 bytes come back intact, with no deadlock.
7. **Accept loop.** Goal: finish `echo_server.c`. Accept clients one after the other, print `connection from <peer>` and `closed <peer>`, and flush the output. Tests: the server serves several clients in a row, over IPv4, IPv6, and dual stack, and logs the peers.

## Run the tests

```
cd solution && make test
```

Expected result for `solution/`: `68 passed, 0 failed` (51 unit checks and 17 end-to-end checks). Stderr also shows two `getaddrinfo: Servname not supported` lines from the bad-port checks. On a host without an IPv6 loopback, the IPv6 checks print SKIP and the total is lower. The unchanged starter in `project/` gives `14 passed, 40 failed` and a non-zero exit code.

## Common mistakes

- Assume that one `send` is one `recv`.
- Ignore the return value of `send` and `recv`, or treat 0 as an error instead of end of file.
- Forget `SO_REUSEADDR`, so that a restart fails with `Address already in use`.
- Use `htons` on the wrong side, or forget it for the port.
- Leave `SIGPIPE` on, so that a client that left kills the server.
- Treat `recv` data as a C string without a terminating NUL.
- Try only the first `getaddrinfo` result.
- Leak the accepted descriptor (a missing `close`) in the accept loop.

## Going further

- Add a length-prefix protocol: a 4-byte big-endian length followed by the payload, with a maximum size. Write `net_send_msg` and `net_recv_msg` with tests.
- Make the server handle each client in a child process (`fork`), and wait for the children with `SIGCHLD`.
- Add a receive timeout with `SO_RCVTIMEO` and close idle clients after 5 seconds. Test it.
- Write a UDP echo server and client with `SOCK_DGRAM`, `sendto`, and `recvfrom`.

## Verification status

Run on 2026-12-14 with GCC 14.2.0, Linux (Debian, glibc 2.41), loopback only:

- `solution/`: `make test` gave `68 passed, 0 failed` (`51 passed, 0 failed` from `test_net` plus the shell checks). `make asan` gave `68 passed, 0 failed`. No `echo_server` process stayed after the tests.
- `project/`: `make` builds with 0 warnings. `make test` gave `14 passed, 40 failed`, exit code 2.
- IPv6: the host has `::1`, so the IPv6 and dual-stack checks ran. On a host without IPv6 they print SKIP: NOT RUN here.
- clang 19: NOT RUN for this module.
- Real network (not loopback), DNS resolution of external names: NOT RUN (tests are offline by design).

## Sources

- https://man7.org/linux/man-pages/man3/getaddrinfo.3.html : `getaddrinfo` (checked). Checks the `getaddrinfo` signature, hints, flags, the loop pattern, and sorting.
- https://man7.org/linux/man-pages/man2/send.2.html : `send`, `MSG_NOSIGNAL`, `MSG_DONTWAIT` (checked).
- https://man7.org/linux/man-pages/man2/recv.2.html : `recv` (checked). Checks the return value 0, short reads, and `MSG_WAITALL`.
- https://man7.org/linux/man-pages/man2/listen.2.html : backlog (checked).
- https://man7.org/linux/man-pages/man2/shutdown.2.html : `shutdown` (checked).
- https://man7.org/linux/man-pages/man7/socket.7.html : socket options (checked).
- https://man7.org/linux/man-pages/man7/ipv6.7.html : IPv6 sockets (checked, partly).
- https://man7.org/linux/man-pages/man3/byteorder.3.html : byte order functions (checked).
- https://en.cppreference.com/w/c/language/struct_initialization : C23 empty initializer (checked).
- https://cwe.mitre.org/data/definitions/120.html : CWE-120 (NOT fetched).
- https://cwe.mitre.org/data/definitions/400.html : CWE-400 (NOT fetched).
- Not checked against a source: `IPV6_V6ONLY` and `bindv6only` text, TIME_WAIT, `accept` error cases, `SOCK_CLOEXEC`, `feature_test_macros(7)`.

Content without a source is the author's own design.
