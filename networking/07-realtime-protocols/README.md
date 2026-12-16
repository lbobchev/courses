# Real-Time Protocols: WebSocket, Server-Sent Events, Long Polling, gRPC, and WebTransport

> **Level:** Intermediate · **Time:** 6-8 hours · **Tested with:** Python 3.13.5 on Linux (standard library only). The code also targets Python 3.15.

## What you will build

You build a WebSocket server core and a Server-Sent Events (SSE) codec in Python. You write the accept-key computation, the upgrade handshake check, the frame encoder and decoder with masking, the assembly of fragmented messages, the close handshake, and a "sans-IO" echo session (a class that takes bytes in and gives bytes out, with no sockets). A given thread-based server wraps the session. You also write the SSE event writer and a parser that handles any split of the input. The tests use the byte examples of RFC 6455 and a raw socket client on `127.0.0.1`.

## What you will learn

- Choose between polling, long polling, SSE, WebSocket, gRPC streaming, and WebTransport for a real-time feature.
- Explain the WebSocket upgrade handshake and the purpose of the accept key.
- Read and write WebSocket frames, and explain masking, fragmentation, ping and pong, and close codes.
- Write the SSE wire format and the reconnect logic (`Last-Event-ID`).
- Explain how gRPC uses HTTP/2, and what the status of WebTransport is.
- Name the security rules for real-time connections: origin checks, limits, authentication, and proxies.

## Before you start

### Prerequisites (skills)

- You can write Python functions and classes, and work with `bytes`.
- You know what HTTP request and response messages look like.
- You know that TCP is a stream of bytes with no message boundaries.

### Setup

1. Make sure that Python 3.13 or newer is installed: `python3 --version`.
2. Go to the folder `project/`.
3. Run `make test`. The tests fail until you finish the tasks. The last line is `N passed, M failed`.
4. To try the finished server by hand, go to `solution/` and run `python3 server.py 8765`. Then connect with a WebSocket client of your choice, for example the browser console: `new WebSocket("ws://127.0.0.1:8765/")`.
5. Run `make clean` to remove `__pycache__` folders.

The files in `project/`:

- `ws.py`: handshake, frames, masking, close handling, assembler, and echo session. Tasks 1 to 7 are here.
- `sse.py`: SSE writer and parser. Task 8 is here.
- `server.py`: the socket loop (given).
- `tests/test_ws.py`, `tests/test_sse.py`: unit tests.
- `tests/test_server.py`: tests with a raw socket client.
- `tests/run.py`: the runner that prints `N passed, M failed`.

## 1. The problem and the options

1. HTTP is a request and response protocol. The client asks, and the server answers. A server cannot send data when it wants. Real-time features (chat, live prices, notifications, collaboration) need the server to send data at any time.
2. The options, from simple to complex:

| Option | Direction | Transport | Use |
|---|---|---|---|
| Polling | client asks again and again | plain HTTP | Simple, slow, wasteful. |
| Long polling | server holds the request | plain HTTP | Works everywhere. One request for each event. |
| SSE | server to client | one long HTTP response | Notifications, feeds, progress. Auto reconnect. |
| WebSocket | both ways | upgraded HTTP connection | Chat, games, editors. |
| gRPC streaming | both ways | HTTP/2 | Service to service calls. |
| WebTransport | both ways, streams and datagrams | HTTP/3 | New. Low latency. |

3. Choose the simplest option that fits. If data only flows from the server to the client, SSE is usually enough, and it works with normal HTTP infrastructure (caches, proxies, authentication).

## 2. Long polling

1. The client sends a request. The server does not answer until an event happens, or until a timeout (for example 30 seconds). Then the client sends the next request at once.
2. It works through every proxy, because it is normal HTTP. The cost is one request, with all headers, for each event, and a delay for events that happen between two requests.
3. The server must keep the idle requests cheap. A thread for each waiting client does not scale. Use asynchronous I/O.
4. Use an event identifier. The client sends the last identifier that it saw. The server then answers with all newer events, so no event is lost between two requests.
5. A timeout must be shorter than the timeout of every proxy on the path. Answer with `204 No Content` on a timeout, and the client asks again.

## 3. Server-Sent Events (WHATWG HTML Standard)

1. SSE is a standard in the HTML Living Standard of the WHATWG, section "Server-sent events". It is not an RFC. The living standard changes with small edits, so read the current version.
2. The server answers a normal `GET` with status 200 and `Content-Type: text/event-stream`. It keeps the response open and writes events as they happen. The text is always UTF-8.
3. If the status is not 200, or the content type is different, the browser fails the connection and does not try again.
4. An event is a block of lines that ends with an empty line. A line is a field with a name and a value, split at the first colon. One space after the colon is removed.

```
event: price
id: 42
retry: 5000
data: {"symbol":"ACME","value":10.5}

```

5. The fields:

| Field | Meaning |
|---|---|
| `data` | One line of the payload. Many `data` lines are joined with a line feed. |
| `event` | The event type. If it is missing, the type is `message`. |
| `id` | The last event identifier. It stays set until a new `id` replaces it. A value with a NUL character is ignored. |
| `retry` | The reconnect delay in milliseconds. The value must be only ASCII digits. |

6. A line that starts with a colon is a comment. A server sends a comment about every 15 seconds, to stop proxies from closing an idle connection.
7. A line ends with CR LF, LF, or CR. A parser must handle all three, and a CR LF pair that is split between two network reads.
8. A blank line dispatches the event. If the data buffer is empty, nothing is dispatched. An empty `data:` line still gives an event with empty data.
9. The data after the last blank line is discarded when the connection ends. A half event is never dispatched.
10. One UTF-8 byte order mark at the start of the stream is removed. The parser must also handle a multi-byte character that is split between two reads. The solution uses an incremental decoder.

```python
def format_event(data, event=None, id=None, retry=None):
    ...
    for line in LINE_END.split(data):
        lines.append(f"data: {line}")
    return ("\n".join(lines) + "\n\n").encode("utf-8")
```

11. If a value of `event` or `id` has a line break, an attacker could add fields or events. The writer must reject it.
12. The browser API is `EventSource`: `new EventSource(url)`. It has `onopen`, `onmessage`, and `onerror`, and `close()`. The property `readyState` is 0 (connecting), 1 (open), or 2 (closed). `new EventSource(url, { withCredentials: true })` sends cookies for a cross-origin request.
13. Reconnect: when the connection drops, the browser waits for the `retry` time and connects again. If an event identifier is set, it sends it in the request header `Last-Event-ID`. The server can then continue after that event. A response with status 204 tells the browser to stop. Redirects 301 and 307 are followed.
14. `EventSource` can send only `GET`, and cannot set request headers. For a token, use a cookie, or a query parameter with a short life, or use `fetch` with a stream reader and write your own parser.
15. With HTTP/1.1, a browser allows 6 connections for each host, so 6 SSE streams use all of them. With HTTP/2 or HTTP/3, many streams share one connection, and this limit does not matter in practice.
16. Disable response buffering in the proxy for this route. For nginx, use `proxy_buffering off` for the location, or send the header `X-Accel-Buffering: no`.

## 4. WebSocket (RFC 6455)

1. RFC 6455 (December 2011) defines WebSocket. It is a Proposed Standard. It is updated by RFC 7936, RFC 8307, and RFC 8441, and it is not obsoleted. RFC 8441 carries WebSocket on HTTP/2 and RFC 9220 carries it on HTTP/3. Both use an extended `CONNECT` request, and in this module you work with the HTTP/1.1 form only.
2. The browser API is `new WebSocket("wss://example.com/chat")`. The scheme `wss` is WebSocket over TLS. Always use `wss` on the Internet.
3. WebSocket gives a two-way connection with messages. A message is text (UTF-8) or binary. It does not give message types, schemas, reconnect, or acknowledgements. Your application must add them.

### 4.1 The opening handshake

1. The client sends a normal HTTP/1.1 `GET` request with these headers:

```
GET /chat HTTP/1.1
Host: server.example.com
Upgrade: websocket
Connection: Upgrade
Sec-WebSocket-Key: dGhlIHNhbXBsZSBub25jZQ==
Sec-WebSocket-Version: 13
Origin: https://app.example.com
```

2. The key is 16 random bytes in base64. The server answers `101 Switching Protocols` with `Sec-WebSocket-Accept`. The value is the base64 of the SHA-1 hash of the key text joined with the fixed GUID `258EAFA5-E914-47DA-95CA-C5AB0DC85B11`. For the key above, the answer is `s3pPLMBiTxaQ9kYGzzhZRbK+xOo=`.

```python
def accept_key(key):
    digest = hashlib.sha1((key + GUID).encode("ascii")).digest()
    return base64.b64encode(digest).decode("ascii")
```

3. The accept key is not a security feature. SHA-1 is fine here. It proves that the server understands WebSocket. It stops a plain HTTP server, or a cache, from answering by accident.
4. The server must check: the method is `GET`, the version is HTTP/1.1, `Upgrade` has the token `websocket`, `Connection` has the token `upgrade`, the key is base64 of 16 bytes, and the version is 13. Header names are case-insensitive, and the values of `Connection` are a list. Browsers often send `keep-alive, Upgrade`.
5. If the version is not 13, answer `426 Upgrade Required` with `Sec-WebSocket-Version: 13`. For other errors, answer `400`.
6. RFC 9931 (March 2026) adds rules for HTTP/1.1 upgrade: a client must not send data before the server confirms the switch. A proxy must not treat the bytes after a failed upgrade as a new request.
7. After the `101` response, the connection is no longer HTTP. Both sides send frames. Bytes of the first frame can arrive in the same read as the handshake request. The session class must use them. The test `test_frame_in_same_read_as_handshake` checks this.

### 4.2 Frames

1. A frame has a header and a payload:

```
 0                   1                   2                   3
 0 1 2 3 4 5 6 7 8 9 0 1 2 3 4 5 6 7 8 9 0 1 2 3 4 5 6 7 8 9 0 1
+-+-+-+-+-------+-+-------------+-------------------------------+
|F|R|R|R| opcode|M| Payload len |    Extended payload length    |
|I|S|S|S|  (4)  |A|     (7)     |             (16/64)           |
|N|V|V|V|       |S|             |                               |
| |1|2|3|       |K|             |                               |
+-+-+-+-+-------+-+-------------+ - - - - - - - - - - - - - - - +
|     Masking-key (0 or 4 bytes), then the payload data          |
```

2. `FIN` is 1 for the last frame of a message. The three `RSV` bits must be 0 unless an extension defines them. A frame with an `RSV` bit that you did not negotiate is a protocol error.
3. The opcodes: `0x0` continuation, `0x1` text, `0x2` binary, `0x8` close, `0x9` ping, `0xA` pong. All other values are reserved, and a receiver must fail the connection.
4. The length: if the 7-bit value is 0 to 125, it is the length. If it is 126, the next 2 bytes are the length. If it is 127, the next 8 bytes are the length, and the top bit must be 0. The sender must use the shortest form. A decoder in this module rejects a longer form.
5. A decoder must check the length against a limit as soon as it reads the header. If it waits for the payload, an attacker can send a header that claims a size of 2^62.
6. A control frame (close, ping, pong) has at most 125 bytes of payload and must not be fragmented.

```python
if opcode in CONTROL_OPCODES and (length > 125 or not fin):
    raise WsError(PROTOCOL_ERROR, "bad control frame")
if length > max_payload:
    raise WsError(TOO_BIG, "frame too big")
```

### 4.3 Masking

1. A client must mask every frame. A server must not mask. A frame in the wrong form is a protocol error.
2. The mask key is 4 random bytes from the client. Byte `i` of the payload is XORed with byte `i mod 4` of the key. The same operation removes the mask.
3. The reason is not secrecy. The key is sent in the frame. Masking protects against attacks on proxies that do not understand WebSocket. Without masking, a script in a browser could send bytes that look like an HTTP request, and poison a cache. The browser, not the script, chooses the key, so the script cannot control the bytes on the wire.
4. A fast Python mask uses big integers: convert the data and the repeated key to integers, XOR, and convert back. A loop over bytes is much slower.
5. The RFC example: the text `Hello` with the key `37fa213d` is `7f9f4d5158`. The full frame is `81 85 37 fa 21 3d 7f 9f 4d 51 58`.

### 4.4 Fragmentation

1. A message can be sent in many frames. The first frame has the opcode of the message (text or binary) and `FIN` = 0. The next frames have opcode 0 (continuation). The last has `FIN` = 1.
2. A sender uses fragments to start to send before it knows the size, and to share the connection. Control frames can come between fragments. A receiver must handle a ping between two fragments.
3. A new text or binary frame in the middle of a fragmented message is an error. A continuation frame with no message in progress is also an error.
4. A text message must be valid UTF-8 as a whole. A character can be split between two frames, so check at the end of the message, not in each fragment. Invalid text gives close code 1007.
5. A receiver must limit the size of the whole message, not only of one frame. An attacker can send many small fragments that never end.

### 4.5 Ping, pong, and close

1. A ping frame asks for a pong frame with the same payload. Use it to check that the peer is alive, and to keep the connection open through proxies. A pong with no ping is allowed, and needs no answer.
2. Close starts with a close frame. The payload is optional. If it exists, it has a 2-byte status code and a UTF-8 reason. The peer answers with a close frame, and then the server closes the TCP connection.
3. The close codes that can be on the wire: 1000 (normal), 1001 (going away), 1002 (protocol error), 1003 (data type not accepted), 1007 (invalid data, for example bad UTF-8), 1008 (policy violation), 1009 (message too big), 1010 (extension missing), 1011 (server error), and 3000 to 4999 (libraries and applications).
4. The codes 1005 (no status), 1006 (abnormal close), and 1015 (TLS failure) are for local use. They must never be in a frame. A close payload with one of them, or with one byte, is a protocol error.
5. A server that finds a protocol error sends a close frame with the right code and closes. The echo session in this module does this.
6. Compression: the extension `permessage-deflate` (RFC 7692, not checked) compresses messages. This module does not implement it. Be careful with compression of messages that mix secrets and attacker data.

### 4.6 Security rules

1. Check the `Origin` header on the server. A browser sends the origin of the page. WebSocket has no same-origin policy for the connection, so any page can open a connection to your server, with the cookies of the user. This is cross-site WebSocket hijacking. Reject a request with an origin that you do not accept.
2. Authenticate the connection. Browser code cannot set an `Authorization` header on a WebSocket. Use a cookie (with `SameSite`), or a one-time token in the first message, or a short-lived ticket from an HTTP call that is put in the URL. A long-lived token in a URL ends up in logs.
3. Use `wss`. A proxy in the middle can break or read plain `ws` traffic.
4. Limit the size of messages, the number of connections for each client, the idle time, and the rate of messages.
5. Treat a message as input from an attacker. Validate it like an HTTP request body.
6. Plan for reconnect. A connection drops often (mobile networks, deploys). The client must reconnect with backoff and jitter, and ask for the events that it missed.
7. A load balancer must support the upgrade and long connections. A rolling deploy closes all connections of a server. Close with code 1001 so that the client knows to reconnect.

## 5. A sans-IO design

1. A sans-IO protocol class does no network I/O. It takes bytes in (`feed(data)`) and returns the bytes to send. The caller reads and writes the socket.
2. Benefits: tests need no sockets or threads (most tests here run in microseconds), the same class works with threads, `asyncio`, or `selectors`, and you can test any split of the input (byte by byte).
3. `EchoSession.feed` has three jobs: wait for the full HTTP request head, do the handshake, and then decode frames in a loop. After a `WsError`, it adds a close frame to the output and sets `closed`.
4. The given `server.py` is 20 lines: read from the socket, call `feed`, write the result, and stop when `closed` is true.
5. The state is a few fields: the input buffer, `upgraded`, `closed`, and the `Assembler`.

## 6. gRPC over HTTP/2 (overview)

1. gRPC is an RPC framework. It uses HTTP/2 as the transport, and Protocol Buffers as the usual message format. Its wire protocol is described in the gRPC repository (`PROTOCOL-HTTP2.md`). It is not an RFC.
2. A call is one HTTP/2 stream. The request has `:method` `POST`, the path `/Service/Method` (case-sensitive), the header `content-type: application/grpc` (a suffix such as `+proto` is allowed), and `te: trailers`. The header `grpc-timeout` sets a deadline: up to 8 digits and a unit (`H`, `M`, `S`, `m`, `u`, `n`).
3. Each message in `DATA` frames has a 5-byte prefix: 1 byte for the compressed flag, and 4 bytes (big-endian) for the message length. Message boundaries are not the same as `DATA` frame boundaries.
4. The response has `:status` 200, even for an error. The result is in the trailers: `grpc-status` (a number) and `grpc-message` (text, percent-encoded). The status must be in the trailers also when the call succeeds.
5. The four call types: unary (one request, one response), server streaming, client streaming, and bidirectional streaming.
6. A browser cannot use the HTTP/2 trailers and the low-level control that gRPC needs. Browsers use gRPC-Web with a proxy.
7. Use gRPC for service to service calls with typed contracts, deadlines, and streaming. Use WebSocket or SSE for browsers.

## 7. WebTransport (overview and status)

1. WebTransport gives a web page low-latency, two-way communication with a server over HTTP/3 (QUIC). It has reliable streams, and also unreliable datagrams. It has no head-of-line blocking between streams.
2. It has two standards. The protocol is the IETF draft `draft-ietf-webtrans-http3` (WebTransport over HTTP/3). On 2026-12-16 the latest revision is -17, and it is in working group last call. It is not an RFC yet. The browser API is a W3C document. The W3C WebTransport specification is a Candidate Recommendation Snapshot (30 July 2026), and it is not yet a W3C Recommendation.
3. This means: the API and protocol can still change in small ways. Browsers have shipped it. Check the support table of your target browsers.
4. WebTransport needs HTTP/3, so it does not work where UDP is blocked. Plan a fallback to WebSocket.
5. This module does not implement WebTransport, because the standard library has no QUIC.

## 8. Choosing, in practice

1. A dashboard that shows live data: SSE. It reconnects by itself, and it works with HTTP/2 and normal authentication.
2. A chat or a shared editor: WebSocket.
3. A game with fast position updates, where old data is not worth a resend: WebTransport datagrams (with a WebSocket fallback), or WebRTC data channels.
4. Calls between your services: gRPC streaming.
5. A system with old proxies that you cannot change: long polling.
6. In all cases, design the messages with an event identifier, so that a client can reconnect and catch up. Add a version to the message format.

## Project tasks

Each `TODO(n)` matches the task with the same number.

1. `accept_key(key)` in `ws.py`: the RFC example must give `s3pPLMBiTxaQ9kYGzzhZRbK+xOo=`.
2. `parse_handshake(raw)`: the checks of section 4.1. Raise `HandshakeError` with 400 or 426.
3. `apply_mask(data, key)`: XOR with the repeated key. Hint: use big integers for speed.
4. `encode_frame` and `decode_frame`: the header forms, masking, and all the checks of section 4.2. `decode_frame` returns `None` for partial data.
5. `valid_close_code` and `parse_close`: the rules of section 4.5.
6. `Assembler.feed`: fragments, control frames between fragments, UTF-8 check at the end, and the message limit.
7. `EchoSession.feed` and `EchoSession.react`: the handshake, the frame loop, echo, pong, close, and error closes.
8. `format_event`, `SseParser.feed`, and `SseParser.line` in `sse.py`: the SSE writer and parser of section 3.

## Run the tests

```
cd solution && make test      # expected last line: 107 passed, 0 failed
cd project  && make test      # fails until the tasks are done
```

## Common mistakes

- Comparing the `Connection` header with the text `Upgrade`. Browsers send a list.
- Ignoring the bytes that come after the handshake request in the same read.
- Checking UTF-8 in each fragment.
- Limiting the frame size but not the message size.
- Masking frames from the server, or not masking frames from the client.
- Echoing a close code of 1005 in a frame.
- Skipping the `Origin` check.
- Putting a long-lived secret in the URL of a WebSocket.
- Splitting SSE input at line breaks of the network reads, instead of keeping a buffer.

## Going further

- Add `Sec-WebSocket-Protocol` negotiation (a sub-protocol) to the handshake.
- Add a heartbeat: the server sends a ping every 20 seconds and closes after 2 missed pongs.
- Write a WebSocket client with the same codec. It must mask its frames.
- Add `Last-Event-ID` support to an SSE endpoint that keeps the last 100 events.

## Verification status

Run on 2026-12-16 with Python 3.13.5 on Linux, loopback only:

- `solution/`: `make test` gave `107 passed, 0 failed`.
- `project/`: `make test` builds and gave `8 passed, 99 failed`, exit code 2.
- The test folders of `project/` and `solution/` are the same (`diff -r` shows no difference).
- Python 3.15.3 (Docker image `python:3.15-slim`, no network, `solution/` only): the test runner gave `107 passed, 0 failed`.
- A real browser, the Autobahn test suite, and a proxy: NOT RUN.

## Sources

- https://www.rfc-editor.org/info/rfc6455 : WebSocket, Proposed Standard, December 2011; updated by RFC 7936, 8307, 8441; not obsoleted (checked 2026-12-16).
- https://www.rfc-editor.org/info/rfc8441 : WebSocket over HTTP/2, September 2018, updates RFC 6455 (checked 2026-12-16).
- https://www.rfc-editor.org/info/rfc9220 : WebSocket over HTTP/3, June 2022 (checked 2026-12-16).
- https://www.rfc-editor.org/info/rfc9931 : optimistic protocol transitions in HTTP/1.1, March 2026, updates RFC 9112 (checked 2026-12-16).
- https://html.spec.whatwg.org/multipage/server-sent-events.html : SSE media type, fields, line endings, BOM, `Last-Event-ID`, 204 stops reconnect, `EventSource` API (checked 2026-12-16).
- https://github.com/grpc/grpc/blob/master/doc/PROTOCOL-HTTP2.md : gRPC headers, 5-byte message prefix, `grpc-status` in trailers, `grpc-timeout` (checked 2026-12-16).
- https://datatracker.ietf.org/doc/draft-ietf-webtrans-http3/ : WebTransport over HTTP/3, draft revision 17, working group last call, not an RFC (checked 2026-12-16).
- https://www.w3.org/TR/webtransport/ : W3C Candidate Recommendation Snapshot, 30 July 2026, not yet a Recommendation (checked 2026-12-16).
- Not confirmed on 2026-12-16 (from the author's knowledge): the exact text of RFC 6455 sections 5 to 7 (the tests contain the byte examples of the RFC and pass), the list of close codes, RFC 7692, the reason for masking, `X-Accel-Buffering`, and the 6-connection limit of browsers.
- Content without a source is the author's own design: the sans-IO session, the limits, and the test list.
