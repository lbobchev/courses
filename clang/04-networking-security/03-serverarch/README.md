# Server Architectures in C: fork, select, poll, and epoll

> **Level:** Advanced · **Time:** 8-10 hours · **Tested with:** ISO C23 (`-std=c23`) on Linux, GCC 14.2 and glibc 2.41 (POSIX.1-2008, Linux `epoll`)

## What you will build

Four small servers that run the same kind of service with four designs. `chat_fork` starts one process for each client and echoes each line back. `chat_select`, `chat_poll`, and `chat_epoll` are single-process chat rooms: a line from one client goes to all other clients. The three chat servers share one library (`chat.c`) for line framing, output queues, and the room. You write the library functions and the three event loops. The tests start each server on `127.0.0.1` and connect up to 300 clients. They send split and merged lines and flood the room with 8 MB. Then they check that a client that does not read cannot block the others.

## What you will learn

- Compare process-per-client servers and event-driven servers, and say what each costs.
- Write an event loop with `select`, `poll`, and `epoll`, and explain why `epoll` scales better.
- Use non-blocking sockets, and handle `EAGAIN`, partial reads, and partial writes.
- Keep an output queue for each client, and protect the server from a client that reads too slowly.
- Frame a line protocol on a byte stream, with a maximum line length.
- Reap child processes so that no zombie stays.
- Free a client without a use-after-free bug inside an event loop.

## Before you start

### Prerequisites (skills)

- You can write C with pointers, `struct`, arrays of pointers, and `malloc` and `free`.
- You know what a TCP socket is, and you can write `socket`, `bind`, `listen`, `accept`, `send`, and `recv`. A short recap is in section 1 of the theory outline.
- You know what a file descriptor is (a small integer that stands for an open file or socket).
- You can use `fork` and `waitpid` in simple form.
- You can use a shell and read `man` pages.

### Setup

You need `gcc` 14 or newer (or `clang` 19 or newer), `make`, a POSIX shell, `ps`, and Linux (`epoll` exists only on Linux). No Internet is needed. The tests use `127.0.0.1` only.

1. Open a terminal and go to the project folder.

   ```
   cd project
   make test      # builds everything and runs the unit tests and the end-to-end tests; fails until the tasks are done
   make           # builds ./chat_fork ./chat_select ./chat_poll ./chat_epoll
   make asan      # same tests with AddressSanitizer and UndefinedBehaviorSanitizer
   make clean
   ```

2. To try a server by hand, open three terminals.

   In terminal 1, start the server.

   ```
   ./chat_epoll 127.0.0.1 9000
   ```

   In terminal 2, connect with `nc` and type a line.

   ```
   nc 127.0.0.1 9000
   ```

   In terminal 3, connect with `nc` too. The line from terminal 2 shows here.

   ```
   nc 127.0.0.1 9000
   ```

Use `-` as the host to listen on IPv4 and IPv6 together. The test run takes about 7 seconds for `solution/`.

The files: `chat.h` and `chat.c` (the shared library), `chat_fork.c`, `chat_select.c`, `chat_poll.c`, and `chat_epoll.c` (the servers), `tests/test_chat.c` (unit tests), `tests/chatdrv.c` (a client that runs a test scenario against a server), and `tests/run.sh` (starts each server and runs the scenarios). The Makefile uses `-D_GNU_SOURCE` because `-std=c23` hides Linux names (`accept4`, `epoll_*`, `MSG_NOSIGNAL`) from the system headers unless you ask for them.

## 1. Recap: sockets and the server loop

1. A TCP server calls `socket`, `bind`, `listen`, then `accept` in a loop. `accept` returns a new descriptor for each client. The listening descriptor stays open.
2. TCP is a byte stream. One `recv` can return half a line or three lines. Your code must keep the unused bytes and look for line ends itself.
3. `send` can accept fewer bytes than you give it. Loop, or keep the rest in a queue.
4. Use `MSG_NOSIGNAL` on `send`. Without it, a write to a closed connection raises `SIGPIPE`, and the default action ends the process.
5. `accept4(fd, nullptr, nullptr, SOCK_NONBLOCK | SOCK_CLOEXEC)` makes the new socket non-blocking and close-on-exec in one call.

## 2. The problem: many clients at once

1. A simple server serves one client until it leaves. During that time the other clients wait. A client that connects and sends nothing blocks everyone. This is not acceptable.
2. The blocking calls are `accept`, `recv`, and `send`. A server must wait for several sources at once: new connections, data from many clients, and room to write to many clients.
3. There are two families of answers.
   - Give each client its own thread of control: one process (`fork`) or one thread for each client. The kernel scheduler does the waiting.
   - Use one thread and ask the kernel which descriptors are ready: `select`, `poll`, or `epoll`. Your program does the scheduling.
4. The old name for the scale goal is the C10K problem: serve 10,000 clients on one computer. The numbers in this module are far lower, but the designs are the same.
5. Other designs exist and are not in this module: a pool of worker threads, one event loop for each CPU core, and `io_uring` (see "Going further").

## 3. Design one: process per client (`fork`)

1. The parent accepts a connection and calls `fork`. The child serves the client and exits. The parent closes its copy of the client descriptor and goes back to `accept`.

```c
for (;;) {
    int fd = accept(listen_fd, nullptr, nullptr);
    if (fd < 0) {
        if (errno != EINTR)
            perror("accept");
        continue;
    }
    pid_t pid = fork();
    if (pid < 0) {
        perror("fork");
        close(fd);
    } else if (pid == 0) {
        close(listen_fd);
        chat_echo_session(fd);
        _exit(0);
    } else {
        close(fd);
    }
}
```

2. Both processes hold both descriptors after `fork`. Close what you do not use: the child closes `listen_fd`, and the parent closes `fd`. If the parent keeps `fd`, the connection does not end when the child closes it, because one copy stays open.
3. Use `_exit` in the child, not `exit`. `exit` runs the `atexit` handlers and flushes the stdio buffers that the child copied from the parent. Output would appear twice.
4. A finished child stays in the process table as a zombie until the parent calls `wait`. Many zombies fill the table. Reap them in a `SIGCHLD` handler.

```c
static void on_sigchld([[maybe_unused]] int sig)
{
    int saved = errno;
    while (waitpid(-1, nullptr, WNOHANG) > 0)
        ;
    errno = saved;
}
```

5. Use a loop in the handler. Signals of the same kind do not queue. If three children end at once, you can get one signal. Save and restore `errno`, because the handler can run between a failing call and the `errno` check in the main code. Install the handler with `sigaction` and `SA_RESTART`, so that `accept` is restarted after the signal. Add `SA_NOCLDSTOP` so that you are not woken for stopped children.
6. The costs: each process has its own page tables and its own stack. Starting a process costs hundreds of microseconds. A 10,000-client load needs 10,000 processes, with 10,000 context switches for a busy server. The memory use is high. The isolation is a benefit: a crash or a security bug in one session does not touch the others.
7. The big limit for a chat: the processes do not share memory. Client A's process cannot send a line to client B's process without help (pipes, shared memory, or a parent hub). This is why `chat_fork` is an echo server. A per-client design suits services where clients do not talk to each other. Examples are a web server, or a database server with one backend per connection.
8. A classic place for the design: `sshd` and PostgreSQL use a process per connection.
9. In the child, the client can be blocking. `chat_echo_session` uses blocking `recv` and `send`. The code is simple because the kernel does the waiting.

## 4. Non-blocking sockets and `EAGAIN`

1. A non-blocking socket never waits. `recv` with no data returns -1 and sets `errno` to `EAGAIN` (the same value as `EWOULDBLOCK` on Linux; test both for portability). `send` with a full buffer returns -1 with `EAGAIN`, or a short count.
2. Event loops need non-blocking sockets. The readiness report says "you can read now". Between the report and your call, the state can change. The report can also be wrong. For example, a packet with a bad checksum was dropped. A blocking call would then freeze the whole server.
3. Set the flag with `fcntl`:

```c
int chat_set_nonblocking(int fd)
{
    int flags = fcntl(fd, F_GETFL);
    if (flags < 0)
        return -1;
    return fcntl(fd, F_SETFL, flags | O_NONBLOCK);
}
```

4. Make the listening socket non-blocking too. Two clients can connect, and one can leave before `accept`. A blocking `accept` would then wait for the next client.
5. `EAGAIN` is not an error. The code in `chat_read` returns the constant `CHAT_WOULD_BLOCK` for it, and the caller does nothing.
6. End of file is `recv` returning 0. An error is -1 with another `errno`. Treat both as "close this client".

## 5. The library: framing, input, output queue (TODO 1 to 4)

1. A client has an input buffer and an output queue. Both belong to the client, so a slow client costs memory only for itself.

```c
typedef struct {
    int fd;
    unsigned id;
    char in[CHAT_LINE_MAX];
    size_t in_len;
    char *out;
    size_t out_len;
    size_t out_cap;
    bool dead;
    bool want_write;
} client;
```

2. **Line framing (TODO 1).** `chat_next_line` looks for `\n` in `c->in`. If it finds one, it copies the line without `\n` and without a `\r` before it. It ends the line with NUL, and it moves the rest of the buffer to the front with `memmove`. It returns the length. A return of 0 is an empty line. If there is no `\n` yet, it returns `CHAT_NO_LINE`. If the buffer is full and still has no `\n`, the line is too long. Return `CHAT_LINE_TOO_LONG`, and the server closes the client.

```c
const char *nl = memchr(c->in, '\n', c->in_len);
if (!nl)
    return c->in_len >= CHAT_LINE_MAX ? CHAT_LINE_TOO_LONG : CHAT_NO_LINE;
size_t used = (size_t)(nl - c->in) + 1;
size_t len = used - 1;
if (len > 0 && c->in[len - 1] == '\r')
    len--;
```

3. Use `memchr`, not `strchr`. The buffer is not a C string. It has no NUL. A client can also send NUL bytes.
4. A maximum line length is a security rule. Without it, a client sends bytes with no `\n`, and the server grows its buffer until memory ends. Here the buffer is fixed, so the rule is part of the data structure.
5. **Reading (TODO 2).** `chat_read` calls `recv` into the free space of `c->in`. It returns the count. It returns 0 for end of file, `CHAT_WOULD_BLOCK` for `EAGAIN`, and -1 for an error. Retry on `EINTR`. If the buffer is already full, return -1. The caller must take lines out first, and `chat_on_readable` does that.
6. The caller reads once for each readiness report, then takes out all complete lines in a loop. This is level-triggered use (section 8). The next report comes if more data is left.
7. **Queue (TODO 3).** `chat_queue` appends bytes to `c->out`. It grows the buffer with `realloc` (doubling, from 256 bytes). If the total would pass `CHAT_OUT_MAX` (64 KiB), it changes nothing and returns -1.

```c
int chat_queue(client *c, const char *data, size_t len)
{
    if (len > CHAT_OUT_MAX - c->out_len)
        return -1;
    size_t need = c->out_len + len;
    if (need > c->out_cap) {
        size_t cap = c->out_cap ? c->out_cap : 256;
        while (cap < need)
            cap *= 2;
        if (cap > CHAT_OUT_MAX)
            cap = CHAT_OUT_MAX;
        char *p = realloc(c->out, cap);
        if (!p)
            return -1;
        c->out = p;
        c->out_cap = cap;
    }
    memcpy(c->out + c->out_len, data, len);
    c->out_len += len;
    return 0;
}
```

8. Write the size test as `len > CHAT_OUT_MAX - c->out_len`. The form `out_len + len > CHAT_OUT_MAX` can overflow for a huge `len`. The subtraction is safe because `out_len <= CHAT_OUT_MAX` always holds.
9. Never assign the result of `realloc` to the old pointer. On failure you lose the block. Use a temporary pointer.
10. **Flush (TODO 4).** `chat_flush` sends from the front of `c->out` with `MSG_NOSIGNAL`. It does this until the queue is empty or `send` returns `EAGAIN`. It removes the sent bytes. It returns the number of bytes that are still queued, or -1 on an error such as `EPIPE` or `ECONNRESET`.
11. A return value above 0 means: "I need to be told when this socket can accept data". That is the write interest (sections 6 to 8).

## 6. Design two: `select`

1. `select(nfds, &readfds, &writefds, &exceptfds, timeout)` waits until a descriptor in a set is ready. The sets are bit masks of type `fd_set`. Fill the sets before each call, because `select` changes them to show the result.

```c
fd_set rfds, wfds;
FD_ZERO(&rfds);
FD_ZERO(&wfds);
FD_SET(listen_fd, &rfds);
int maxfd = listen_fd;
for (size_t i = 0; i < room.count; i++) {
    const client *c = room.clients[i];
    FD_SET(c->fd, &rfds);
    if (c->out_len > 0)
        FD_SET(c->fd, &wfds);
    if (c->fd > maxfd)
        maxfd = c->fd;
}
if (select(maxfd + 1, &rfds, &wfds, nullptr, nullptr) < 0)
    continue;
```

2. The first argument is the highest descriptor number plus one, not a count.
3. The limit is `FD_SETSIZE`, normally 1024. `FD_SET` with a descriptor of 1024 or more writes outside the set. That is undefined behavior and a memory-corruption bug. Close such a connection before you add it. `chat_accept(&room, listen_fd, FD_SETSIZE)` does this with its last argument.
4. The cost of each call is O(n). The kernel copies the sets and scans all bits up to `maxfd`. Your code scans the sets again to find the ready ones. For 1000 clients with 1 active, you do 1000 units of work to serve one.
5. Ask for write readiness only when the output queue is not empty. A socket with free buffer space is nearly always writable. If you always ask, `select` returns at once, and the loop spins at 100% CPU.
6. Order of work in one round: handle the ready clients first, then accept, then sweep the dead clients. Clients that you add during the round are not in the sets. You must not look at them in this round. The code takes `n = room.count` before the loop.
7. `select` also changes the timeout on Linux. Use `pselect` or `poll` for new code if you need a signal-safe wait.
8. Where `select` is still fine: a few descriptors, or code that must run on very old systems.

## 7. Design three: `poll`

1. `poll(fds, nfds, timeout)` takes an array of `struct pollfd` with `fd`, `events`, and `revents`. There is no fixed limit like `FD_SETSIZE`. The kernel does not change `events`, only `revents`, so you can reuse the array.

```c
fds[0] = (struct pollfd){ .fd = listen_fd, .events = POLLIN };
for (size_t i = 0; i < n; i++) {
    const client *c = room.clients[i];
    fds[i + 1] = (struct pollfd){ .fd = c->fd,
                                  .events = (short)(POLLIN | (c->out_len > 0 ? POLLOUT : 0)) };
}
if (poll(fds, (nfds_t)(n + 1), -1) < 0)
    continue;
```

2. `revents` can hold `POLLHUP` (the peer hung up) and `POLLERR` even if you did not ask for them. Treat them like `POLLIN`. The next `recv` shows the real state (0 or an error), and the server closes the client. `POLLNVAL` means the descriptor is not open. That is a bug in your code.
3. A negative `fd` in the array is ignored by `poll`. This is a simple way to remove an entry without compacting the array.
4. The cost is still O(n) for each call. The kernel scans all entries, and you scan all entries. `poll` removes the size limit but not the scaling problem.
5. The slot numbers map to clients: slot `i + 1` is client `i`. The mapping is valid only while you do not add or remove clients between the `poll` call and the use of `revents`. This is why the sweep comes last in the round.

## 8. Design four: `epoll` (Linux)

1. `epoll` keeps the interest list in the kernel. You add a descriptor once with `epoll_ctl`. `epoll_wait` returns only the ready descriptors. The cost depends on the number of ready descriptors, not on the number of watched ones.

```c
int ep = epoll_create1(EPOLL_CLOEXEC);
struct epoll_event lev = { .events = EPOLLIN, .data.ptr = nullptr };
epoll_ctl(ep, EPOLL_CTL_ADD, listen_fd, &lev);

struct epoll_event events[MAX_EVENTS];
int n = epoll_wait(ep, events, MAX_EVENTS, -1);
```

2. The `data` field comes back with each event. Put a pointer to your client in `data.ptr`. Then you need no lookup table. Use `data.ptr = nullptr` as a mark for the listening socket.
3. Change the interest with `EPOLL_CTL_MOD`. This is how you turn `EPOLLOUT` on when the queue is not empty, and off when it is empty.

```c
static void sync_interest(int ep, client *c)
{
    bool want = c->out_len > 0;
    if (c->dead || want == c->want_write)
        return;
    struct epoll_event ev = { .events = EPOLLIN | (want ? EPOLLOUT : 0u), .data.ptr = c };
    if (epoll_ctl(ep, EPOLL_CTL_MOD, c->fd, &ev) == 0)
        c->want_write = want;
}
```

4. Closing a descriptor removes it from the epoll set, if no duplicate of it exists (for example after `fork` or `dup`). You do not need `EPOLL_CTL_DEL` for a simple server. Use it when the same open file has more than one descriptor.
5. **Use after free.** An event batch can hold two events for one client. A client can be freed while the batch still points at it. Never call `client_free` inside the batch loop. Mark the client `dead`, skip dead clients, and free them after the loop in `room_sweep`. The same rule holds for the other loops.
6. Level-triggered and edge-triggered. The default is level-triggered: `epoll_wait` reports a descriptor for as long as it is ready, as `select` and `poll` do. With `EPOLLET` (edge-triggered), you get one report when the state changes. You must read until `EAGAIN`, and write until `EAGAIN`. If you stop early, you may never get a second report. Edge-triggered code is faster for some loads, and it has more bugs. This module uses level-triggered. "Going further" has an edge-triggered task.
7. `epoll` has one more trap for `fork`: a forked child shares the epoll instance with the parent. Do not use `epoll` and `fork` together without care.
8. The module sweeps all clients after each batch to update the interest (`sync_interest` for every client). That is O(n), like the broadcast itself, because every line goes to every client. A real server tracks which clients got new output.

## 9. The shared room and the broadcast

1. The room is an array of client pointers. The functions `room_add`, `chat_accept`, `room_broadcast`, `chat_on_readable`, `chat_on_writable`, and `room_sweep` are given. They do the work that is the same for the three loops. So the loops show only the waiting API.
2. `room_broadcast` formats `"<id>: <line>\n"`, queues it for every other client, and tries to send it at once with `chat_flush`. If the queue is full or the send fails, it marks that client `dead`. It never waits.

```c
static void send_to(client *c, const char *text, size_t len)
{
    if (c->dead)
        return;
    if (chat_queue(c, text, len) < 0 || chat_flush(c) < 0)
        c->dead = true;
}
```

3. **The slow client.** A client that does not read fills its kernel buffers, then its queue. At 64 KiB the server marks it dead and closes it. This is a policy choice. The other choices are: block (bad: one client stops all), drop messages (the client sees gaps), or grow the queue without limit (the server runs out of memory). Disconnect is simple and safe. The last test sends 8 MB of lines while one client never reads. It checks that the reader gets all lines and that the slow client is cut.
4. The welcome line `welcome <id>` is queued with the same function. Ids start at 1 and grow. They are not reused.
5. The room has a maximum of `CHAT_MAX_CLIENTS` (1000). `chat_accept` closes the new connection when the room is full or when the descriptor number is too high for the loop.
6. A malformed line cannot corrupt the server. The line buffer has a fixed size, the line is cut at `CHAT_LINE_MAX`, and `%.*s` in `snprintf` uses the exact length.

## 10. Compare the designs

| | fork | select | poll | epoll |
|---|---|---|---|---|
| Waiting is done by | the kernel scheduler | your loop | your loop | your loop |
| Clients that share state | hard (IPC) | easy | easy | easy |
| Limit | process count, memory | `FD_SETSIZE` 1024 | descriptors per process | descriptors per process |
| Cost of one wait | none (blocking calls) | O(n) | O(n) | O(ready) |
| Isolation of clients | strong | none | none | none |
| Portability | POSIX | POSIX | POSIX | Linux only |
| One slow or crashing client | harms only itself | a bug can stop all | a bug can stop all | a bug can stop all |

1. In a single-process design, one bug (a blocking call, a crash, or an endless loop) stops all clients. Discipline in the loop is the price of the speed.
2. A CPU-heavy request blocks an event loop. The usual answer is a worker thread pool for heavy work, with the loop only for I/O.
3. Other systems use the same ideas: `kqueue` on BSD and macOS, I/O completion ports on Windows, and `libuv`, `libevent`, and `libev` as portable wrappers. Their design is an event loop with a set of descriptors, like `epoll`.
4. Measure before you choose. For 100 clients the four designs are close. The difference shows at thousands of clients with few active ones.

## 11. Test a concurrent server

1. A concurrent server needs concurrent tests. One client that sends and reads one message does not find a blocking bug. The test driver `chatdrv` opens several connections at once and checks the order of events.
2. Tests in this module: a second client is served while the first is idle. A line sent in two parts gives one reply. Two lines in one `send` give two replies. A CRLF line works. An empty line gives nothing. A 2100-byte line without a newline closes that client and not the others. 300 clients each send a line, and each receives 299 lines (and no line twice). An 8 MB flood runs with a client that never reads.
3. Do not use `sleep` to wait for a message. Use `poll` with a timeout, and fail when the timeout ends. To check that nothing arrives ("silence"), wait for a short time (100 to 150 ms). This is the one place where a delay is needed.
4. Listen on `127.0.0.1` and port 0. The server prints the port, and the script reads it from the log.
5. Kill every server in a `trap`, and check with `pgrep` that no process stays.
6. For the fork server, test for zombies. After the clients leave, `ps -o stat= --ppid <pid>` must show no `Z`.
7. A test that depends on kernel buffer sizes can be flaky. The 8 MB flood is larger than the possible buffers (the default maximum send buffer on Linux is 4 MiB), so the slow client must be cut. A system with a larger `net.ipv4.tcp_wmem` maximum needs a larger flood.

## 12. Common failure patterns

1. The server works with 1 client and freezes with 2: a blocking call in the loop.
2. 100% CPU with idle clients: write interest is always on, or an `EAGAIN` case is treated as "retry now".
3. Messages arrive late until another event comes: a missed readiness (edge-triggered code that did not read until `EAGAIN`).
4. A crash after a client leaves: a freed client is still in the array or in an event batch.
5. The server runs out of descriptors (`EMFILE`): `accept` fails, and level-triggered `poll` returns at once, again and again. Raise the limit (`ulimit -n`) or stop accepting for a while.
6. Zombies in `ps`: no `wait` in the fork server.
7. A leak of one descriptor for each client: the parent forgot `close(fd)` after `fork`.

## Coming from another language

In Java, a thread for each client matches the `fork` design, and `java.nio` with a `Selector` is `epoll`. In Python, `selectors` and `asyncio` wrap the same calls. In JavaScript, the Node.js event loop is built on `epoll` (with `libuv`), and a callback is the handler for a ready descriptor. In C you write the loop, the buffers, and the state of each client yourself.

## Project tasks

1. **Line framing.** Goal: write `chat_next_line` in `chat.c`. Hints: `memchr`, `memmove`, strip `\r`, return `CHAT_LINE_TOO_LONG` for a full buffer without `\n`. Tests: partial lines, several lines, CRLF, empty lines, a full buffer, and a line of exactly `CHAT_LINE_MAX - 1` bytes.
2. **Read.** Goal: write `chat_read`. Hints: `recv` into the free space, `EINTR`, `EAGAIN`. Tests: no data gives `CHAT_WOULD_BLOCK`, data is appended, end of file gives 0, and a read stops at the free space.
3. **Queue.** Goal: write `chat_queue`. Hints: the overflow-safe test, `realloc` with a temporary pointer. Tests: appended data keeps order, a too large item changes nothing, and the limit is `CHAT_OUT_MAX` exactly.
4. **Flush.** Goal: write `chat_flush`. Hints: `send` with `MSG_NOSIGNAL`, `EAGAIN` ends the loop, `memmove` the rest. Tests: a full send, a partial send on a small buffer where the data arrives in order after more flushes, and `-1` after the peer closes.
5. **Reap children.** Goal: write the `SIGCHLD` handler in `chat_fork.c`. Hints: `waitpid(-1, nullptr, WNOHANG)` in a loop, save `errno`. Tests: after the clients leave, the server has no zombie child.
6. **Fork loop.** Goal: write the accept loop in `chat_fork.c`. Hints: close the right descriptors in the right process, use `_exit`. Tests: two clients at the same time, a reconnect, and a long line that closes only its own client.
7. **Select loop.** Goal: write the loop in `chat_select.c`. Hints: rebuild the sets each round, ask for write only when `out_len > 0`, take `room.count` before the loop, sweep last. Tests: chat between 3 clients, 300 clients, and the flood with a slow client.
8. **Poll loop.** Goal: write the loop in `chat_poll.c`. Hints: slot 0 is the listening socket, and treat `POLLHUP` and `POLLERR` as readable. Tests: the same as for `select`.
9. **Epoll loop.** Goal: write the loop in `chat_epoll.c`. Hints: `data.ptr` for the client, `nullptr` for the listener, no `client_free` in the batch, and call `sync_interest` and `room_sweep` after it. Tests: the same as for `select`.

## Run the tests

```
cd solution && make test
```

Expected result for `solution/`: `182 passed, 0 failed` (68 unit checks and 114 end-to-end checks). In `project/`, the starter builds with no warning. The tests fail until you finish the tasks (`26 passed, 73 failed` at the start).

## Common mistakes

- Use a blocking socket in an event loop.
- Treat `EAGAIN` as an error and close the client.
- Free a client inside the event batch, and use it again in the same batch.
- Ask for write readiness all the time, so that the loop spins.
- Call `FD_SET` with a descriptor of 1024 or more.
- Forget to close the client descriptor in the parent after `fork`, or the listening descriptor in the child.
- Let the output queue of a slow client grow without a limit.
- Treat the input buffer as a C string, or let a line grow without a limit.

## Going further

- Change `chat_epoll` to edge-triggered mode (`EPOLLET`). Read and write until `EAGAIN`. Run all the tests.
- Add a thread pool. The event loop accepts and reads, and workers do a slow task (for example, a hash of each line). Hand off with a queue.
- Add a benchmark. Start 1000 clients (raise `ulimit -n` and `CHAT_MAX_CLIENTS`), send 100 lines each, and measure time for each design. Compare `select` (it needs a change for 1024) with `poll` and `epoll`.
- Read about `io_uring` (a Linux interface where you submit I/O requests in a ring buffer and get the results back). Write a small echo server with it. Use the `liburing` library if it is installed.

## Verification status

Run on 2026-12-15 with GCC 14.2.0, Linux (Debian, glibc 2.41), loopback only:

- `solution/`: `make test` gave `182 passed, 0 failed` in three runs of about 7 seconds each. `make asan` gave `182 passed, 0 failed`. No server process stayed after the tests.
- `project/`: `make` builds with 0 warnings. `make test` gave `26 passed, 73 failed`, exit code 2.
- clang 19: NOT RUN for this module.
- More than 300 clients, descriptors above 1024, and `EMFILE` behavior: NOT RUN.
- IPv6 (`-` as host, `::1`): NOT RUN. The tests use `127.0.0.1` only.
- `io_uring` and edge-triggered `epoll`: not built in this module.

## Sources

Sources listed, not re-read for this module. Facts come from the author's knowledge and from running the tests.

- https://man7.org/linux/man-pages/man2/select.2.html : `select`, `FD_SETSIZE`.
- https://man7.org/linux/man-pages/man2/poll.2.html : `poll`, `POLLHUP`, `POLLERR`, `POLLNVAL`.
- https://man7.org/linux/man-pages/man7/epoll.7.html : `epoll` overview, level-triggered and edge-triggered modes.
- https://man7.org/linux/man-pages/man2/epoll_ctl.2.html : `EPOLL_CTL_MOD`, removal on `close`.
- https://man7.org/linux/man-pages/man2/accept.2.html : `accept4`, `SOCK_NONBLOCK`.
- https://man7.org/linux/man-pages/man2/send.2.html : `MSG_NOSIGNAL`.
- https://man7.org/linux/man-pages/man2/waitpid.2.html : `WNOHANG`.
- https://man7.org/linux/man-pages/man2/sigaction.2.html : `SA_RESTART`, `SA_NOCLDSTOP`.
- https://man7.org/linux/man-pages/man7/signal-safety.7.html : functions allowed in a signal handler.
- http://www.kegel.com/c10k.html : the C10K problem (not confirmed in detail).
- https://man7.org/linux/man-pages/man7/io_uring.7.html : `io_uring` (further reading only).
- https://en.cppreference.com/w/c/language/constexpr : C23 `constexpr`.
- https://en.cppreference.com/w/c/language/attributes/maybe_unused : `[[maybe_unused]]`.
- Not from a source: the module design, the 64 KiB queue limit, the test list, and the numbers in the verification section.

Content without a source is the author's own design.
