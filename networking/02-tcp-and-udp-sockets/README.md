# TCP and UDP Sockets in Python

> **Level:** Intermediate · **Time:** 5-6 hours · **Tested with:** Python 3.13.5 and Python 3.15.3 (standard library only) on GNU/Linux; `ss` from iproute2 for the examples

## What you will build

You build a small socket library, `netsock.py`. It has these parts:

- A TCP message protocol. Each message has a 4-byte length and then the data. `send_msg` and `recv_msg` work in spite of partial reads.
- An incremental frame decoder for non-blocking code.
- An echo server for many clients. It uses one thread and the `selectors` module. It handles partial writes, a slow client and a half-closed connection.
- A UDP request function with a timeout, retries and a longer wait for each retry.
- Helpers that set socket options: `SO_REUSEADDR`, `TCP_NODELAY` and keepalive.

All tests run on `127.0.0.1` with port 0. The kernel picks a free port. The tests need no Internet and no root rights.

## What you will learn

- Explain what TCP guarantees and what it does not guarantee.
- Explain the three-way handshake, flow control, the close sequence, `TIME_WAIT` and `RST`.
- Write a message protocol on top of a byte stream, and handle partial reads and partial writes.
- Choose socket options for a server: `SO_REUSEADDR`, backlog, `TCP_NODELAY` and keepalive.
- Explain how UDP differs from TCP, and write a UDP client that survives packet loss.
- Write a single-threaded server with `selectors`.
- Inspect sockets with `ss`.

## Before you start

### Skills you need

- You can write Python functions, classes and exceptions.
- You can use threads in a simple way (the tests start servers in a thread).
- You know what an IP address and a port are. A port is a 16-bit number that selects one program on a host.
- You can use a Linux shell.

### Setup

You need Python 3.13 or newer, GNU Make and Linux. The socket options `TCP_KEEPIDLE`, `TCP_KEEPINTVL` and `TCP_KEEPCNT` exist on Linux. The tests use them.

1. Go to the project folder.

   ```
   cd project
   ```

2. Run the tests. They fail at first.

   ```
   make test
   ```

3. Do the tasks in `netsock.py`. Each task has a `TODO(n)` mark. The last line of the output has the form `N passed, M failed`.

4. Remove the cache files.

   ```
   make clean
   ```

The finished code is in `solution/`.

## 1. What a socket is

1. A socket is an endpoint of communication. In Python, `socket.socket` wraps the system call interface of the operating system. On Linux, a socket is a file descriptor.
2. The type chooses the service. `SOCK_STREAM` is TCP, a reliable ordered byte stream. `SOCK_DGRAM` is UDP, a service for single datagrams.
3. A TCP connection has four identifying values: local address, local port, remote address and remote port. One listening port can serve many connections. Each accepted connection is a new socket.
4. The call order of a TCP server is `socket`, `bind`, `listen`, then `accept` in a loop. The call order of a client is `socket`, `connect`.

```python
import socket

server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
server.bind(("127.0.0.1", 0))
server.listen(128)
host, port = server.getsockname()

client = socket.create_connection((host, port), timeout=2)
conn, peer = server.accept()
```

5. Port 0 in `bind` asks the kernel for a free port. `getsockname` tells you the number. Tests use this to avoid port conflicts.
6. The listening socket and the accepted socket are different. Close the accepted socket when you finish with the client. Keep the listening socket.
7. `socket.create_connection` resolves the name, tries each address and returns a connected socket. Use it in clients. The module `socket` has a context manager: `with socket.socket(...) as s:` closes the socket at the end.

## 2. What TCP gives you

1. The Transmission Control Protocol is defined in RFC 9293. It is Internet Standard STD 7. It obsoletes RFC 793, the original text from 1981.
2. TCP gives a reliable, ordered, bidirectional byte stream between two endpoints. The receiver gets every byte once and in order, or the connection fails.
3. TCP does this with sequence numbers, acknowledgments, a checksum and retransmission after a timeout.
4. TCP does not keep message boundaries. It does not promise a delivery time. It does not tell the application when the peer reads the data.
5. A successful `send` only means that the kernel took the data. It does not mean that the peer got it.
6. If the network breaks, TCP can take minutes to notice. Applications need timeouts of their own (section 9).

## 3. The three-way handshake

1. A client starts a connection with a segment that has the SYN flag and an initial sequence number (ISN). The server answers with SYN and ACK, and its own ISN. The client sends an ACK. Then both sides are in the `ESTABLISHED` state.
2. The ISN is not zero. It must be hard to predict, so that an attacker cannot guess it. RFC 9293 says how to generate it.
3. Both sides send options in the SYN segments. The Maximum Segment Size (MSS) says how many data bytes fit in one segment. The window scale option (RFC 7323) allows windows larger than 64 KiB. Selective acknowledgments (SACK, RFC 2018) let the receiver report gaps.
4. The handshake costs one round trip before the client can send data. TCP Fast Open (RFC 7413, Experimental) can save it, but few networks support it. Do not depend on it.
5. In Python, `connect` blocks until the handshake finishes or fails. A refused connection raises `ConnectionRefusedError`. A host that does not answer raises `TimeoutError`, if you set a timeout. Always set one.
6. The kernel completes the handshake for a listening socket. It puts the finished connections in a queue. `accept` takes one out of the queue.

## 4. A byte stream needs framing

1. If you call `send` two times with 10 bytes each, the receiver can get 20 bytes in one `recv`, or 5 and 15, or one byte at a time. The boundaries are lost.
2. `recv(n)` returns between 1 and `n` bytes. It returns `b""` only when the peer has closed its sending side (end of stream).
3. So an application protocol needs framing, a rule that tells where a message ends. These are the common rules:
   1. Fixed size messages.
   2. A delimiter, for example a newline. The data must never contain it, or you must escape it.
   3. A length prefix: a fixed-size number, then that many bytes. This works for binary data.
   4. Close the connection at the end of the message. This allows one message only.
4. This module uses a 4-byte unsigned length in network byte order (big-endian), then the payload. In Python, `struct.Struct("!I")` does the conversion.
5. A reader needs a function that reads exactly `n` bytes. It must loop, because `recv` can return less.

```python
def recv_exact(sock, size):
    chunks = []
    received = 0
    while received < size:
        chunk = sock.recv(size - received)
        if not chunk:
            raise IncompleteRead(received, size)
        chunks.append(chunk)
        received += len(chunk)
    return b"".join(chunks)
```

6. The end of the stream has two cases. If it comes before the first header byte, the peer closed between messages. That is normal. If it comes inside a message, the message is lost. That is an error. The function `recv_msg` returns `None` in the first case and raises an exception in the second case.
7. A peer can send a length of 4 GiB. Check the length against a maximum before you read the body or allocate memory. This is a basic rule for every protocol parser.
8. `sock.sendall(data)` sends all data. It loops over `send` for you. After an exception, you do not know how much was sent, so close the connection.

## 5. Flow control, congestion control and Nagle

1. Flow control protects the receiver. The receiver tells the sender its window: how many bytes it can accept now. If the application does not read, the window closes. The sender then stops, and `send` blocks. This is the back pressure of TCP.
2. Congestion control protects the network. The sender limits the data in flight with a congestion window. It starts small (slow start) and grows, and it reduces the window when it sees loss (RFC 5681). CUBIC (RFC 9438) is a well-known algorithm. RFC 9293 requires that an implementation uses congestion control.
3. Both mechanisms are the reason why a new connection is slow at first, and why a long-lived connection can be faster than many short ones. This is the reason for connection pools and keep-alive in HTTP.
4. The Nagle algorithm collects small writes while earlier data has no acknowledgment. It reduces the number of small packets. RFC 9293 says that an implementation should have it, and that an application must be able to turn it off for one connection.
5. Nagle and delayed acknowledgments can work against each other. A request that you send in two small writes can wait for the delayed ACK of the first write. The result is a delay of tens of milliseconds for each request.
6. The fix is to send a request in one `send` call. For latency-sensitive protocols, you also turn the algorithm off with `TCP_NODELAY`.

```python
sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
```

7. `TCP_NODELAY` is not a speed switch. If you write many tiny pieces, you now send many tiny packets. Collect the data in your program first.

## 6. Closing a connection

1. `close()` frees the file descriptor. The kernel then sends the remaining data and a FIN segment. The FIN means "I send no more data".
2. TCP closes each direction on its own. `shutdown(socket.SHUT_WR)` sends the FIN and keeps the socket open for reading. This is a half-close (RFC 9293, section 3.6.1).
3. A half-close is a clean way to say "this is the end of my request". The server reads until end of stream, answers, and closes. The client reads the answer until end of stream.
4. The side that closes first goes into `TIME_WAIT` after the close sequence. The state lasts 2 times the Maximum Segment Lifetime (MSL). RFC 9293 takes the MSL to be 2 minutes. It makes sure that late packets of the old connection do not enter a new one that uses the same four values.
5. A server that restarts can fail with `Address already in use` because of old connections in `TIME_WAIT`. The option `SO_REUSEADDR` solves this on Linux. It lets `bind` work if no socket listens on the address. Set it before `bind` on every listening socket.
6. A client that opens very many short connections to one server can use up its local ports in `TIME_WAIT`. The fix is to reuse connections.
7. A reset (RST) segment ends a connection at once. It is sent when:
   1. No socket listens on the port. The client sees `ConnectionRefusedError`.
   2. An application closes a socket that still has unread received data. RFC 9293 says that the implementation should send a RST then, to show that data was lost.
   3. The program aborts the connection on purpose.
   4. A segment arrives for a connection that does not exist, for example after a reboot.
8. The peer sees `ConnectionResetError` when it reads or writes after a RST. The data in flight is lost. So a server must read the request data before it closes the socket.
9. A write to a connection that the peer closed gives `BrokenPipeError` or `ConnectionResetError`. Python ignores the `SIGPIPE` signal, so you get an exception and the program does not stop.

## 7. Server options: backlog, reuse and many clients

1. `listen(backlog)` sets the size of the accept queue. It holds connections that finished the handshake and wait for `accept`. If the queue is full, new connections wait or fail. The Linux manual page `listen(2)` describes this.
2. The kernel caps the value with `/proc/sys/net/core/somaxconn`. Since Linux 5.4 the default is 4096. Before that it was 128.
3. A separate queue holds half-open connections. A flood of SYN segments (a SYN flood) can fill it. SYN cookies are the usual defense. RFC 4987 describes the attack and the common mitigations.
4. `SO_REUSEPORT` lets many sockets bind the same port. The kernel then spreads the connections between them. It is for multi-process servers. Use it only when you know why.
5. A server has three ways to handle many clients:
   1. One thread (or process) for each connection. The code is simple. Each thread costs memory, and thousands of threads are expensive.
   2. One thread with non-blocking sockets and an event loop. This is the model in this module (section 10).
   3. A framework on top of the event loop, for example `asyncio`. It uses the same system calls.
6. Look at the sockets of a program with `ss`:

```
ss -tlnp
ss -tan state established
ss -tn 'sport = :8080'
ss -u -a
```

7. In the `ss -tl` output, the columns `Recv-Q` and `Send-Q` of a listening socket show the current and the maximum size of the accept queue. A `Recv-Q` that stays high means that the program does not call `accept` fast enough.

## 8. UDP

1. The User Datagram Protocol is defined in RFC 768. It is Internet Standard STD 6. RFC 9868 (October 2025) updates it with a way to add options.
2. A UDP header has 8 bytes: source port, destination port, length and checksum.
3. UDP sends one datagram per `sendto` call. The receiver gets the whole datagram with one `recvfrom` call, or nothing. The boundaries stay.
4. UDP has no connection, no retransmission, no order and no flow control. A datagram can be lost, duplicated or reordered. The application must handle this.
5. The size limit is 65507 bytes of data for IPv4 (65535 minus 20 bytes of IP header and 8 bytes of UDP header). In practice, keep a datagram below the path MTU to avoid IP fragmentation. DNS uses 1232 bytes for this reason (RFC 9715).
6. If your buffer in `recv` is smaller than the datagram, the rest of the datagram is lost without an error. Use a buffer of 65535 bytes.
7. RFC 8085 gives guidelines for applications that use UDP. Important points: an application must have its own congestion control if it sends much data, it must use a checksum, and it must not send faster than the path allows.
8. A client that needs an answer uses a timeout and retries:
   1. Send the request.
   2. Wait for the answer for a fixed time.
   3. If no answer arrives, send again and wait longer (exponential backoff).
   4. After a maximum number of attempts, give up.
9. If a retry is possible, the request must be safe to repeat, or the server must detect duplicates with an identifier. A reply can also arrive after the client gave up.
10. A `connect` call on a UDP socket does not send anything. It sets the default peer. The kernel then drops datagrams from other sources. On Linux, a connected UDP socket also receives ICMP errors, for example "port unreachable". This shows as `ConnectionRefusedError` on the next call. An unconnected socket does not get these errors (`udp(7)`).

```python
with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
    sock.connect(address)
    sock.settimeout(0.5)
    sock.send(payload)
    reply = sock.recv(65535)
```

## 9. Timeouts and keepalive

1. A blocking socket call can wait for a very long time. `settimeout(seconds)` limits each call. After the time, the call raises `TimeoutError`. `settimeout(None)` means blocking with no limit. `settimeout(0)` means non-blocking.
2. A timeout of a socket applies to each call, not to a whole operation. If you read 100 chunks, each one can take the full time. For an operation limit, compute a deadline and set a new timeout before each call.
3. There are four timeouts to think about: connect, read of the next piece of data, write, and the whole operation.
4. A peer can vanish with no FIN or RST (a power loss, a cable pulled, a NAT table that expired). The local side then waits for ever. Two tools help:
   1. TCP keepalive. After an idle time, the kernel sends probes. RFC 9293 says that keepalive must be off by default, and that the default idle time must be at least two hours. So the default is too long for most programs.
   2. An application heartbeat or a read timeout. This works through proxies and is easy to test.
5. On Linux, set keepalive for one socket with these options. The values are in seconds, and the count is a number of probes.

```python
sock.setsockopt(socket.SOL_SOCKET, socket.SO_KEEPALIVE, 1)
sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_KEEPIDLE, 60)
sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_KEEPINTVL, 10)
sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_KEEPCNT, 4)
```

6. This example detects a dead peer after about 60 + 4 x 10 = 100 seconds of silence. The names `TCP_KEEPIDLE`, `TCP_KEEPINTVL` and `TCP_KEEPCNT` are Linux names. Other systems use other names.
7. `TCP_USER_TIMEOUT` (Linux 2.6.37 and later) limits how long sent data may stay unacknowledged before the kernel closes the connection with `ETIMEDOUT`. It is useful when you cannot add a heartbeat.

## 10. Many clients in one thread with `selectors`

1. A non-blocking socket never waits. If no data is ready, `recv` raises `BlockingIOError`. If the send buffer is full, `send` raises `BlockingIOError` or sends only part of the data.
2. A selector tells you which sockets are ready. `selectors.DefaultSelector()` uses `epoll` on Linux. You register a socket with the events that you want: `EVENT_READ`, `EVENT_WRITE` or both. You can attach one object to each registration. This module attaches a `Connection` object.
3. The loop has this shape:

```python
sel = selectors.DefaultSelector()
sel.register(listener, selectors.EVENT_READ, None)
while True:
    for key, events in sel.select(timeout=0.02):
        if key.data is None:
            accept(key.fileobj)
        else:
            if events & selectors.EVENT_READ:
                on_readable(key.data)
            if events & selectors.EVENT_WRITE:
                on_writable(key.data)
```

4. A readable listening socket means "a connection waits". Call `accept` once, set the new socket to non-blocking, and register it.
5. On a readable client socket, call `recv` once. Feed the bytes to a `FrameDecoder`. It keeps the bytes of an unfinished message for the next call, and it returns the complete messages.
6. Do not call `send` in a loop until all data is gone. The client can be slow, and then your single thread would block. Put the output in a buffer. Ask for `EVENT_WRITE` only while the buffer is not empty. When the socket is writable, call `send` once and remove what the kernel took.
7. Ask for `EVENT_WRITE` all the time and the loop will spin, because a socket is nearly always writable.
8. Back pressure: if a client sends but does not read the answers, the output buffer grows without limit. The server in this module stops reading from a client while its output buffer is above `HIGH_WATER` (256 KiB). The TCP window of that client then closes and the sender slows down. Other clients are not affected.
9. Half-close: when `recv` returns `b""`, the peer will send no more. There can still be answers in the buffer. Remember `peer_closed`, stop asking for read events, and close the socket when the buffer is empty.
10. A peer that sends an oversize length gets its connection closed. The other clients are not affected. A decoder that raises `ValueError` makes this simple.
11. Python threads can run this server in a test: start `serve_forever` in a thread, connect clients, call `stop`, join the thread.
12. One thread can serve many thousands of idle connections. A slow function in one handler stops all the others. Keep handlers short and do not call blocking functions in them.

## Project tasks

1. **`make_listener` (`TODO(1)`)**. Create a TCP socket. Set `SO_REUSEADDR`. Bind, listen with the backlog and return the socket. The test reads the option back.
2. **`tune_connection` (`TODO(2)`)**. Set `TCP_NODELAY`. If `keepalive` is `(idle, interval, count)`, enable `SO_KEEPALIVE` and set the three Linux options.
3. **`recv_exact` (`TODO(3)`)**. Read exactly `size` bytes with a loop. On end of stream, raise `IncompleteRead(received, size)`. A test sends one byte at a time.
4. **`send_msg` (`TODO(4)`)**. Send the header and the payload with `sendall`. Raise `ValueError` if the length does not fit in 4 bytes.
5. **`recv_msg` (`TODO(5)`)**. Read the header and the body. Return `None` for a clean end between messages. Raise an exception for an end inside a message. Raise `ValueError` for a length above `max_size`, before you read the body.
6. **`FrameDecoder.feed` (`TODO(6)`)**. Add bytes to a buffer. Return every complete message. Keep the tail. A test feeds one byte at a time.
7. **`EchoServer._on_readable` (`TODO(7)`)**. Read, decode, append the echo to the output buffer and call `self._refresh(conn)`. Handle end of stream, errors and oversize messages.
8. **`EchoServer._on_writable` (`TODO(8)`)**. Send what the kernel takes, remove it from the buffer and refresh. Tests include a client that never reads, and 25 clients at the same time.
9. **`udp_request` (`TODO(9)`)**. Connect a UDP socket. Attempt number `n` waits `timeout * 2**n` seconds. After `retries + 1` attempts, raise `TimeoutError`. The fake server in the tests drops the first datagrams.

The complete loop (`serve_forever`), `_accept`, `_close` and `_refresh` are in the starter. Read them before you start task 7.

## Run the tests

```
cd solution
make test
```

Expected last line for `solution/`: `35 passed, 0 failed`.

In `project/` before your work, the last line is `1 passed, 34 failed`. The command exits with a non-zero code while a test fails.

## Common mistakes

- You assume that one `send` gives one `recv`. TCP has no message boundaries.
- You call `recv(n)` and assume that it returns `n` bytes.
- You treat `b""` from `recv` as "no data yet". It means end of stream. With a timeout, you get `TimeoutError` for "no data yet".
- You read a length prefix and then allocate that much memory with no limit.
- You forget `SO_REUSEADDR` and then you get `Address already in use` after a restart.
- You call blocking `send` inside the event loop. One slow client stops all clients.
- You close a socket that has unread data. The peer gets a reset and can lose your last answer.
- You use `TCP_NODELAY` and still write one byte at a time.
- You do not set a timeout on `connect` and on `recv`.
- For UDP, you use a `recv` buffer that is too small. Or you retry a request that is not safe to repeat.

## Going further

1. Add an idle timeout to the echo server. Close a connection that has no data for 30 seconds. Use a dictionary of last-activity times and the select timeout.
2. Add a limit for the total number of connections. Stop calling `accept` when the limit is reached and show what the client sees.
3. Write a UDP echo server with `selectors`, and add a random loss to it to test your client.
4. Measure the Nagle delay. Send a request with two small `send` calls, and again with one call. Compare the time for 1000 requests with and without `TCP_NODELAY`.

## Verification status

- `make test` in `solution/`: `35 passed, 0 failed` (Python 3.13.5). Eight repeated runs gave the same line. The tests also pass with Python 3.15.3 in a container (`Ran 35 tests ... OK`).
- `make test` in `project/`: `1 passed, 34 failed` (the stubs fail as intended).
- `diff -r project/tests solution/tests`: no difference.
- `make clean` in both folders removes `__pycache__`. No build output stays.
- NOT RUN: the `ss` commands in section 7 are not part of the tests (the tests are offline and do not call system tools).
- Not confirmed: the meaning of `Recv-Q` and `Send-Q` for a listening socket in `ss` (section 7) was not checked in the `ss(8)` page.
- Not confirmed: the speed claims in section 5 (delay of tens of milliseconds) are typical values and not measured here.

## Sources

- https://www.rfc-editor.org/info/rfc9293 : TCP, STD 7, obsoletes RFC 793; keepalive off by default and at least two hours (section 3.8.4); Nagle algorithm (section 3.7.4); half-close (section 3.6.1); MSL of 2 minutes; default MSS (checked 2026-12-16).
- https://www.rfc-editor.org/info/rfc768 : UDP, header and datagram service (checked 2026-12-16).
- https://www.rfc-editor.org/info/rfc9868 : transport options for UDP, updates RFC 768 (October 2025) (checked 2026-12-16).
- https://www.rfc-editor.org/info/rfc8085 : UDP usage guidelines (checked 2026-12-16).
- https://www.rfc-editor.org/info/rfc7323 and https://www.rfc-editor.org/info/rfc2018 : window scale, SACK (checked 2026-12-16).
- https://www.rfc-editor.org/info/rfc7413 : TCP Fast Open, Experimental (checked 2026-12-16).
- https://www.rfc-editor.org/info/rfc5681 and https://www.rfc-editor.org/info/rfc9438 : TCP congestion control; CUBIC (obsoletes RFC 8312) (checked 2026-12-16).
- https://www.rfc-editor.org/info/rfc4987 : SYN flooding and mitigations (checked 2026-12-16).
- https://www.rfc-editor.org/info/rfc9715 : 1232-byte limit for DNS over UDP (checked 2026-12-16).
- https://man7.org/linux/man-pages/man2/listen.2.html : backlog is the queue of established connections; capped by `somaxconn`, default 4096 since Linux 5.4 (checked 2026-12-16).
- https://man7.org/linux/man-pages/man7/socket.7.html : `SO_REUSEADDR` semantics (checked 2026-12-16).
- https://man7.org/linux/man-pages/man7/tcp.7.html : `TCP_NODELAY`, `TCP_KEEPIDLE`, `TCP_KEEPCNT`, `TCP_USER_TIMEOUT` (checked 2026-12-16).
- https://man7.org/linux/man-pages/man7/udp.7.html : UDP on Linux, ICMP errors only on connected sockets (checked 2026-12-16).
- https://man7.org/linux/man-pages/man8/ss.8.html : the `ss` tool (page exists; options not read in full) (checked 2026-12-16).
- https://docs.python.org/3.13/library/socket.html and https://docs.python.org/3.13/library/selectors.html : socket API, timeouts, `selectors` (checked 2026-12-16).

Content without a source is the author's own design. The values 256 KiB (`HIGH_WATER`) and the retry settings are design choices of the project.
