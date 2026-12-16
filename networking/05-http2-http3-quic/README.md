# HTTP/2, QUIC, and HTTP/3: Frames, Streams, HPACK, and Variable-Length Integers

> **Level:** Intermediate · **Time:** 5-7 hours · **Tested with:** Python 3.13.5 on Linux (standard library only). The code also targets Python 3.15.

## What you will build

You build the binary layer of HTTP/2 as a Python library. It has a frame encoder and decoder for the 9-byte frame header. It has parsers for the frames `SETTINGS`, `WINDOW_UPDATE`, `DATA`, and `HEADERS`. It has a flow-control window. It has an HPACK decoder with the static table and the dynamic table. It also has the variable-length integer of QUIC. No network is used. The tests use the byte examples of the RFCs.

## What you will learn

- Explain why HTTP/2 replaced the one-request-at-a-time model of HTTP/1.1, and which problem it did not solve.
- Read and write HTTP/2 frames, and explain streams, multiplexing, and flow control.
- Encode and decode HPACK integers, and decode a header block with the static and dynamic tables.
- Explain why QUIC runs on UDP, and how it removes head-of-line blocking.
- Explain connection migration, 0-RTT, and the replay risk of 0-RTT.
- Explain how a client learns that a server speaks HTTP/3 (`Alt-Svc` and HTTPS records).
- Encode and decode the QUIC variable-length integer.

## Before you start

### Prerequisites (skills)

- You can write Python functions and classes, and use `bytes`, `int.from_bytes`, and `struct`.
- You know the HTTP request and response model: method, status code, header fields, body.
- You know that TCP is an ordered byte stream and that UDP sends separate datagrams.

### Setup

1. Make sure that Python 3.13 or newer is installed: `python3 --version`.
2. Go to the folder `project/`.
3. Run `make test`. The tests fail until you finish the tasks. The last line is `N passed, M failed`.
4. Run `make clean` to remove `__pycache__` folders.

The files in `project/`: `h2codec.py` (the library; your tasks are here), `tests/test_h2.py` (the tests), `tests/run.py` (the runner).

To look at a real connection, run these commands against any HTTPS server. They are not part of the tests.

```
curl -v --http2 https://example.com/ -o /dev/null
curl -v --http3 https://example.com/ -o /dev/null
curl -sI https://example.com/ | grep -i alt-svc
```

The option `--http3` needs a `curl` that is built with HTTP/3 support. Many builds have none.

## 1. The standards

1. HTTP/2 is RFC 9113 (June 2022). It obsoletes RFC 7540 and RFC 8740. Do not use RFC 7540.
2. HPACK, the header compression of HTTP/2, is RFC 7541 (May 2015).
3. QUIC is a set of documents. RFC 9000 defines the transport. RFC 9001 defines how TLS 1.3 secures QUIC. RFC 9002 defines loss detection and congestion control. All three are from May 2021. RFC 8999 defines the properties that do not change between QUIC versions (not checked).
4. RFC 9369 defines QUIC version 2 (May 2023). It is almost the same as version 1. Its main purpose is to stop network devices from depending on version 1.
5. HTTP/3 is RFC 9114 (June 2022). QPACK, its header compression, is RFC 9204 (June 2022).
6. The semantics (methods, status codes, header fields) are the same in all HTTP versions. They are in RFC 9110. Only the way to carry them changes.
7. WebSocket on HTTP/2 is RFC 8441. WebSocket on HTTP/3 is RFC 9220. Both use an extended `CONNECT` request.

## 2. Why HTTP/2: the problem with HTTP/1.1

1. HTTP/1.1 has one response at a time on a connection. A slow response blocks the next request (head-of-line blocking at the HTTP level).
2. Browsers worked around this with 6 connections per host. Websites worked around it with domain sharding, sprites, and inlining. These tricks cost memory, TLS handshakes, and TCP slow start for each connection.
3. HTTP/1.1 sends header fields as text on every request. A cookie of 500 bytes is sent again with each request.
4. HTTP/2 uses one connection per origin. It splits messages into binary frames. Frames of different requests mix on the connection. This is multiplexing.
5. HTTP/2 adds header compression, flow control for each stream, and a priority hint system. The original priority tree of RFC 7540 is deprecated in RFC 9113. RFC 9218 (Extensible Priorities) replaces it (RFC 9218 not checked).
6. Browsers use HTTP/2 only over TLS, with the ALPN identifier `h2`. The clear-text variant (`h2c`) exists, but RFC 9113 removed the `Upgrade: h2c` method of starting it.

## 3. The HTTP/2 connection

1. A client starts with a fixed preface of 24 bytes, `PRI * HTTP/2.0\r\n\r\nSM\r\n\r\n`. The preface looks like an invalid HTTP/1.1 request on purpose. An old server rejects it.
2. Then each side sends a `SETTINGS` frame.
3. A stream is an independent sequence of frames for one request and response. A client opens a stream with a new, odd stream identifier. Stream identifiers only grow. A closed stream identifier is never used again.
4. Stream 0 is the connection itself. `SETTINGS`, `PING`, and `GOAWAY` use stream 0. `DATA` and `HEADERS` never use stream 0.
5. The identifier has 31 bits. The first bit of the 4-byte field is reserved. A sender sets it to 0. A receiver ignores it.
6. A request is a `HEADERS` frame, then zero or more `DATA` frames. The `END_STREAM` flag marks the last frame of one side.
7. A header block that is too large for one frame continues in `CONTINUATION` frames. No other frame can come between them.
8. HTTP/2 does not send a status line. The method, the target, and the status code are pseudo-header fields: `:method`, `:scheme`, `:authority`, `:path`, and `:status`. They come first in the block. Header names are lower case.

## 4. Frames (RFC 9113, section 4 and 6)

1. Each frame has a 9-byte header and a payload:

```
+-----------------------------------------------+
|                 Length (24)                   |
+---------------+---------------+---------------+
|   Type (8)    |   Flags (8)   |
+-+-------------+---------------+-------------------------------+
|R|                 Stream Identifier (31)                      |
+=+=============================================================+
|                   Frame Payload (0...)                      ...
```

2. The length counts the payload only. The default maximum payload is 16384 bytes. A receiver can raise the limit with `SETTINGS_MAX_FRAME_SIZE` up to 16777215. A frame that is larger than the limit is a `FRAME_SIZE_ERROR`.
3. The frame types:

| Type | Value | Use |
|---|---|---|
| `DATA` | 0x0 | Body bytes. |
| `HEADERS` | 0x1 | Start a stream. Carries a header block. |
| `PRIORITY` | 0x2 | Deprecated priority signal. |
| `RST_STREAM` | 0x3 | End one stream with an error code. |
| `SETTINGS` | 0x4 | Connection parameters. |
| `PUSH_PROMISE` | 0x5 | Server push. |
| `PING` | 0x6 | Measure the round trip. Check that the peer is alive. |
| `GOAWAY` | 0x7 | Graceful shutdown of the connection. |
| `WINDOW_UPDATE` | 0x8 | Give more flow-control credit. |
| `CONTINUATION` | 0x9 | More header block bytes. |

4. An endpoint must ignore a frame of an unknown type. This is how HTTP/2 can get extensions.
5. The decoder must handle partial data. If fewer than 9 bytes are in the buffer, or fewer than `9 + length` bytes, it returns `None`. It returns the number of bytes that it used, so that the next frame stays in the buffer.
6. Check the length against the limit as soon as the 9 header bytes are there. If you wait for the full payload first, an attacker can make you buffer 16 MB.

```python
def decode_frame(buf, max_frame_size=DEFAULT_MAX_FRAME_SIZE):
    if len(buf) < 9:
        return None
    length = int.from_bytes(buf[:3], "big")
    if length > max_frame_size:
        raise H2Error(FRAME_SIZE_ERROR, "frame larger than the limit")
    ...
```

7. Padding: a `DATA` or `HEADERS` frame with the flag `PADDED` (0x8) starts with one byte for the pad length. The padding bytes are at the end. The pad length must be less than the payload length. Padding hides the real size of the data.
8. A `HEADERS` frame with the flag `PRIORITY` (0x20) has 5 extra bytes (dependency and weight) before the header block. The parser skips them.
9. A connection error ends the whole connection: the endpoint sends `GOAWAY` and closes. A stream error ends one stream with `RST_STREAM`. The error codes include `PROTOCOL_ERROR` (1), `FLOW_CONTROL_ERROR` (3), `FRAME_SIZE_ERROR` (6), and `COMPRESSION_ERROR` (9).

## 5. SETTINGS (RFC 9113, section 6.5)

1. `SETTINGS` has a list of 6-byte entries: a 16-bit identifier and a 32-bit value. The payload length must be a multiple of 6.
2. The settings:

| Name | Id | Default | Note |
|---|---|---|---|
| `HEADER_TABLE_SIZE` | 1 | 4096 | Size of the HPACK dynamic table that the sender can decode. |
| `ENABLE_PUSH` | 2 | 1 | Only 0 or 1. |
| `MAX_CONCURRENT_STREAMS` | 3 | no limit | Servers often use 100 or more. |
| `INITIAL_WINDOW_SIZE` | 4 | 65535 | At most 2^31 - 1. |
| `MAX_FRAME_SIZE` | 5 | 16384 | From 16384 to 16777215. |
| `MAX_HEADER_LIST_SIZE` | 6 | no limit | A hint. |

3. The receiver must acknowledge each `SETTINGS` frame with an empty `SETTINGS` frame that has the flag `ACK` (0x1). An ACK with a payload is a `FRAME_SIZE_ERROR`.
4. `SETTINGS` always uses stream 0. A different stream is a `PROTOCOL_ERROR`.
5. A receiver must ignore a setting that it does not know. The test keeps an unknown setting in the list, and the caller decides.
6. A value that is out of range is an error: `ENABLE_PUSH` over 1 is `PROTOCOL_ERROR`. `INITIAL_WINDOW_SIZE` over 2^31 - 1 is `FLOW_CONTROL_ERROR`. `MAX_FRAME_SIZE` outside its range is `PROTOCOL_ERROR`.

## 6. Flow control (RFC 9113, section 5.2 and 6.9)

1. Flow control stops a fast sender from filling the memory of a slow receiver. Only `DATA` frames use it.
2. Each stream has a window, and the connection has a window. The default size is 65535 bytes. A sender can send at most the smaller of the two windows.
3. When the receiver has processed data, it sends `WINDOW_UPDATE` with an increment. The sender adds the increment to the window. The increment is from 1 to 2^31 - 1. An increment of 0 is a `PROTOCOL_ERROR`.
4. A window can never be more than 2^31 - 1. If a `WINDOW_UPDATE` would push it above this limit, it is a `FLOW_CONTROL_ERROR`.
5. A sender must not send more than the window. A receiver that gets more treats it as an error.
6. A change of `INITIAL_WINDOW_SIZE` changes the windows of all open streams by the difference. A window can become negative in this case. The `FlowWindow` class in this module does not model this case.
7. Flow control hurts when the window is too small for the bandwidth-delay product. A fast network with a 65535-byte window is slow. Large servers raise the window to 1 MB or more.

```python
class FlowWindow:
    def __init__(self, size=65535):
        self.available = size

    def consume(self, count):
        if count > self.available:
            raise H2Error(FLOW_CONTROL_ERROR, "window exceeded")
        self.available -= count
```

## 7. HPACK (RFC 7541)

1. HPACK compresses header fields. It does not use a general algorithm such as gzip. A general algorithm that works on a mix of secret and attacker data leaks the secret through the size of the output. The attacks CRIME and BREACH show this. HPACK works on whole fields, so an attacker can only guess a whole value.
2. HPACK has three tools: a static table of 61 common fields, a dynamic table that both sides build during the connection, and Huffman coding for strings.
3. The static table has the indexes 1 to 61. Index 2 is `:method: GET`. Index 4 is `:path: /`. Index 8 is `:status: 200`.
4. The dynamic table has the indexes from 62 upward. Index 62 is the newest entry. A new entry goes in front, and all other indexes move up by one. When the table is full, the oldest entries are removed.
5. The size of an entry is the length of the name, plus the length of the value, plus 32. The table has a capacity in bytes. The peer sets the maximum with `SETTINGS_HEADER_TABLE_SIZE`. The encoder can lower it with a size update at the start of a header block.
6. An entry that is larger than the capacity is not stored. It empties the table.
7. An integer has a prefix of N bits in the first byte. If the value is less than 2^N - 1, it fits in the prefix. If not, the prefix is all ones. Then the rest of the value (value minus 2^N - 1) follows in groups of 7 bits, the least significant group first. The high bit of each byte says "more bytes follow".

```python
def encode_integer(value, prefix_bits, flags=0):
    limit = (1 << prefix_bits) - 1
    if value < limit:
        return bytes([flags | value])
    out = bytearray([flags | limit])
    value -= limit
    while value >= 128:
        out.append(value % 128 + 128)
        value //= 128
    out.append(value)
    return bytes(out)
```

8. The RFC example: the number 1337 with a 5-bit prefix is the 3 bytes `1f 9a 0a`. The prefix gives 31. The rest is 1306 = 10 × 128 + 26. So the next bytes are 26 + 128 = 0x9a and 10 = 0x0a.
9. A decoder must limit the integer size. A stream of bytes with the high bit set can make an endless integer. This module stops after 5 groups.
10. The first bits of a field representation:

| First bits | Meaning | Prefix |
|---|---|---|
| `1` | Indexed header field. | 7 bits |
| `01` | Literal field, add to the dynamic table. | 6 bits |
| `001` | Dynamic table size update. | 5 bits |
| `0000` | Literal field, do not add. | 4 bits |
| `0001` | Literal field, never add (the field is sensitive). | 4 bits |

11. A literal field has the name as an index (if the prefix value is not 0) or as a string, then the value as a string. A string has a length with a 7-bit prefix. The high bit of the first byte says that Huffman coding is used.
12. The "never indexed" form tells a proxy that it must not add the field to a table when it forwards it. Use it for `Authorization` and for short secret cookies.
13. The decoder in this module does not decode Huffman-coded strings. It raises `COMPRESSION_ERROR`. The Huffman table of RFC 7541 (appendix B) has 257 entries. Real clients use Huffman coding, so a real server needs it. See "Going further".
14. A size update must be the first thing in a header block. The new size must not be above the setting. A size update after a header field is a `COMPRESSION_ERROR`.
15. Any decoding error in HPACK is a connection error. The two tables would no longer match, so the connection cannot continue.

Example from RFC 7541, appendix C.3, three requests without Huffman coding. The decoder keeps its table from one block to the next.

```
82 86 84 41 0f 77 77 77 2e 65 78 61 6d 70 6c 65 2e 63 6f 6d
  :method GET, :scheme http, :path /, :authority www.example.com  (added; table size 57)
82 86 84 be 58 08 6e 6f 2d 63 61 63 68 65
  same fields; "be" is index 62; cache-control: no-cache added (table size 110)
```

## 8. Server push and its removal

1. A server can send `PUSH_PROMISE` to send a response before the client asks. The idea was to save a round trip for files that the page needs.
2. In practice it did not work well. The server does not know what the browser has in its cache. Pushed data that the browser already has wastes bandwidth.
3. Chrome disabled push by default in version 106, and other Chromium browsers followed. Its data showed that 1.25% of HTTP/2 sites used push in 2021, and a later check showed 0.7%. Many HTTP/3 servers and clients never implemented push.
4. A client can set `SETTINGS_ENABLE_PUSH` to 0, and then a server must not push. Do this in new clients.
5. The replacements are `103 Early Hints` (RFC 8297, not checked) and `<link rel="preload">`. Early Hints let the server send `Link` headers before the final response, so the browser can start to fetch files.

## 9. Why QUIC (RFC 9000)

1. HTTP/2 fixed head-of-line blocking at the HTTP level, but TCP still has it. TCP delivers bytes in order. If one packet is lost, all streams on the connection wait for the retransmission. On a lossy network, one HTTP/2 connection can be slower than six HTTP/1.1 connections.
2. A change in TCP is hard. TCP is in the kernels of operating systems and in network devices that look into packets (middleboxes). They block new options.
3. QUIC runs over UDP, so it works in user space and can change fast. Its headers and payload are encrypted. A middlebox cannot depend on them. Only a few bits of the first byte, the version, and the connection identifiers are visible.
4. QUIC has streams as a basic feature. Each stream has its own order. A lost packet blocks only the streams that have data in it.
5. QUIC includes TLS 1.3 in its handshake (RFC 9001). A new connection needs one round trip for transport and encryption. TCP with TLS 1.3 needs two.
6. QUIC has its own loss detection and congestion control (RFC 9002). The default algorithm is like NewReno. Implementations can use others, for example CUBIC or BBR.
7. A QUIC connection has connection identifiers. They do not depend on the IP address and the port. If the client changes its network (Wi-Fi to mobile), it continues the same connection. This is connection migration. The client first checks the new path with a probe, to stop an attacker from redirecting traffic.
8. Because the packets are encrypted, a firewall that blocks UDP port 443 forces a fallback to HTTP/2 over TCP. Clients must always have this fallback.

## 10. Variable-length integers in QUIC (RFC 9000, section 16)

1. QUIC uses a variable-length integer for lengths, stream identifiers, and offsets. The two highest bits of the first byte give the length: `00` is 1 byte, `01` is 2 bytes, `10` is 4 bytes, `11` is 8 bytes. The other bits are the value in network byte order.
2. The usable range is 0 to 2^62 - 1.

| Length | Value range | Example |
|---|---|---|
| 1 | 0 to 63 | `25` is 37 |
| 2 | 64 to 16383 | `7b bd` is 15293 |
| 4 | 16384 to 2^30 - 1 | `9d 7f 3e 7d` is 494878333 |
| 8 | 2^30 to 2^62 - 1 | `c2 19 7c 5e ff 14 e8 8c` is 151288809941952652 |

3. An encoder uses the shortest form. A decoder accepts a longer form: `40 25` is also 37.

```python
def encode_varint(value):
    if value < 0 or value >= 1 << 62:
        raise ValueError("value out of range")
    for length, prefix in ((1, 0), (2, 1), (4, 2), (8, 3)):
        if value < 1 << (8 * length - 2):
            return (value | prefix << (8 * length - 2)).to_bytes(length, "big")
```

## 11. HTTP/3 and QPACK (RFC 9114, RFC 9204)

1. HTTP/3 maps HTTP semantics to QUIC streams. A request uses one bidirectional QUIC stream. HTTP/3 has no stream multiplexing of its own, so it needs fewer frame types: `DATA`, `HEADERS`, `SETTINGS`, `GOAWAY`, and a few others. QUIC does flow control and stream ending.
2. QPACK compresses the headers. HPACK needs frames in order, and this would bring head-of-line blocking back to QUIC. QPACK sends the dynamic table updates on a separate unidirectional stream. A request can refer only to entries that the decoder has acknowledged. Or it can accept that the stream waits (blocked streams), up to a limit that the decoder sets.
3. QPACK has the same security point as HPACK. A field with a secret value can use a literal form that is never added to the table.
4. HTTP/3 has a control stream for the `SETTINGS` frame. It has no `WINDOW_UPDATE` and no `PING`, because QUIC has these functions.

## 12. 0-RTT and its replay risk

1. With a session ticket from an earlier connection, a QUIC or TLS 1.3 client can send application data in its first flight. This is 0-RTT (early data). It saves one round trip.
2. 0-RTT data has no replay protection. An attacker who records the first flight can send it again to the server. The server can run the request two times.
3. The rule: a server must accept early data only for requests that are safe to repeat. An HTTP server can answer `425 Too Early` (RFC 8470, not checked) for other requests. The client then retries after the handshake.
4. A proxy that terminates TLS adds the header `Early-Data: 1` to a request that came in early data, so that the application can decide.
5. A `GET` that changes state, for example "buy now", is a bug in the first place. With 0-RTT, it is also a security bug.

## 13. How a client finds HTTP/3

1. A client does not know in advance that a server speaks HTTP/3. A name does not say it. The client uses one of two ways.
2. `Alt-Svc` (RFC 7838, April 2016): a server that was reached with HTTP/1.1 or HTTP/2 adds a header. The client remembers it for `ma` seconds and tries QUIC next time.

```
Alt-Svc: h3=":443"; ma=86400
```

3. An `HTTPS` DNS record (RFC 9460, November 2023) says it before the first connection. The record can have an `alpn` parameter with `h3`, and an address hint. With it, the client can start with QUIC and does not need an earlier visit.
4. A good client races a QUIC attempt and a TCP attempt, and uses the first one that works. This is like the "Happy Eyeballs" idea.
5. Check what a name publishes: `dig HTTPS example.com` (the tool `dig` is not used in the tests).

## 14. Adoption today

1. The W3Techs survey page for December 2026 says that 41.9% of all websites use HTTP/3.
2. All major browsers and most CDNs support HTTP/3. A server on Linux can use `nginx`, `Caddy`, or `h2o`, or a library such as `quiche` or `ngtcp2`.
3. The standard library of Python has no HTTP/2 or HTTP/3 server. This is why this module works on the codec only.
4. In production, put HTTP/3 and HTTP/2 on a proxy or a CDN at the edge. The application server behind it often speaks HTTP/1.1.
5. Remember the security work for the edge: limit the number of streams, the size of header lists, and the rate of control frames. Many attacks on HTTP/2 used these. The rapid reset attack (2023) opened and cancelled many streams in a short time.

## Project tasks

Each `TODO(n)` in `h2codec.py` matches the task with the same number.

1. `encode_frame` and `decode_frame`: the 9-byte header and the payload. Return `None` for partial data. Check the length limit early.
2. `encode_settings` and `parse_settings`: the 6-byte entries, the ACK flag, and the checks of section 5.
3. `encode_window_update`, `parse_window_update`, and `FlowWindow` (`consume` and `credit`).
4. `data_payload` and `headers_fragment`: remove padding and the priority fields. Use the helper `_strip_padding`.
5. `encode_integer` and `decode_integer`: the HPACK integer. Match the three examples of RFC 7541, appendix C.1.
6. `HpackDecoder`: `lookup`, `_evict`, `add`, and `decode`. Match the three request examples of appendix C.3. The table sizes after each block are 57, 110, and 164.
7. `encode_varint` and `decode_varint`: the QUIC integer. Match the examples of RFC 9000, appendix A.

## Run the tests

```
cd solution && make test      # expected last line: 75 passed, 0 failed
cd project  && make test      # fails until the tasks are done
```

## Common mistakes

- Reading a frame length from the wrong number of bytes. The length field has 3 bytes, not 4.
- Forgetting to clear the reserved bit of the stream identifier.
- Waiting for the full payload before you check the length limit.
- Putting the new entry at the end of the dynamic table. The newest entry has the lowest index.
- Counting the entry size as the sum of the name and the value. Add 32.
- Allowing a `SETTINGS` ACK with a payload, or a `WINDOW_UPDATE` with the increment 0.
- Enabling 0-RTT for requests that change state.

## Going further

- Add the Huffman decoder with the table from RFC 7541, appendix B. Test with the examples of appendix C.4.
- Write the HPACK encoder, and make sure that it never indexes `authorization` and `cookie` fields.
- Write a state machine for a stream (idle, open, half-closed, closed) from RFC 9113, section 5.1.
- Decode a QUIC long header (flags, version, connection identifier lengths) from RFC 9000, section 17.2.

## Verification status

Run on 2026-12-16 with Python 3.13.5 on Linux:

- `solution/`: `make test` gave `75 passed, 0 failed`.
- `project/`: `make test` builds and gave `7 passed, 68 failed`, exit code 2.
- The test folders of `project/` and `solution/` are the same (`diff -r` shows no difference).
- Python 3.15.3 (Docker image `python:3.15-slim`, no network, `solution/` only): the test runner gave `75 passed, 0 failed`.
- A test against a real HTTP/2 or HTTP/3 server: NOT RUN: tests are offline by design.
- The HPACK Huffman decoder: not implemented.

## Sources

- https://www.rfc-editor.org/info/rfc9113 : HTTP/2, June 2022, obsoletes RFC 7540 and 8740; the JSON record shows no "obsoleted by" (checked 2026-12-16).
- https://www.rfc-editor.org/info/rfc7541 : HPACK, Proposed Standard, May 2015 (checked 2026-12-16; the RFC Editor JSON record shows no "obsoleted by" and no "updated by").
- https://www.rfc-editor.org/info/rfc9000 : QUIC transport, Proposed Standard, May 2021 (checked 2026-12-16; the RFC Editor JSON record shows no "obsoleted by" and no "updated by").
- https://www.rfc-editor.org/info/rfc9001 : TLS for QUIC, May 2021 (checked 2026-12-16).
- https://www.rfc-editor.org/info/rfc9002 : QUIC loss detection and congestion control, May 2021 (checked 2026-12-16).
- https://www.rfc-editor.org/info/rfc9369 : QUIC version 2, May 2023 (checked 2026-12-16).
- https://www.rfc-editor.org/info/rfc9114 : HTTP/3, Proposed Standard, June 2022 (checked 2026-12-16).
- https://www.rfc-editor.org/info/rfc9204 : QPACK, June 2022; blocked streams, separate encoder and decoder streams, CRIME-like risk (checked 2026-12-16).
- https://www.rfc-editor.org/info/rfc7838 : Alt-Svc, April 2016 (checked 2026-12-16).
- https://www.rfc-editor.org/info/rfc9460 : SVCB and HTTPS records, November 2023 (checked 2026-12-16).
- https://www.rfc-editor.org/info/rfc8441 : WebSocket over HTTP/2, September 2018 (checked 2026-12-16).
- https://www.rfc-editor.org/info/rfc9220 : WebSocket over HTTP/3, June 2022 (checked 2026-12-16).
- https://developer.chrome.com/blog/removing-push : push disabled in Chrome 106, 1.25% and 0.7% usage, Early Hints as an alternative (checked 2026-12-16).
- https://w3techs.com/technologies/details/ce-http3 : 41.9% of websites use HTTP/3, December 2026 (checked 2026-12-16).
- Not confirmed on 2026-12-16 (from the author's knowledge): the removal of the h2c upgrade in RFC 9113, RFC 8999, RFC 9218, RFC 8297, RFC 8470, the exact byte layout of the frame types, the HPACK examples of appendix C (the tests contain them and pass), the 2023 rapid reset attack, the QUIC claim "one round trip" and the default congestion control.
- Content without a source is the author's own design: the 5-group limit of the integer decoder, the refusal of Huffman strings, and the test list.
