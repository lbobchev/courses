# HTTP Semantics and HTTP/1.1: Methods, Caching, Cookies, and a Safe Parser

> **Level:** Intermediate · **Time:** 6-8 hours · **Tested with:** Python 3.13.5 on Linux (standard library only). The code also targets Python 3.15.

## What you will build

You build the core of a small HTTP/1.1 server on raw sockets. You write the request parser with size limits. You write the rules that decide where a message body ends, and these rules stop request smuggling. You write chunked encoding and decoding. You write entity tags (`ETag`) and the answer `304 Not Modified`. You write the logic for keep-alive connections. The tests start the server on `127.0.0.1` with port 0 and send raw bytes to it.

## What you will learn

- Explain what a method, a status code, and a header mean in HTTP, and which methods are safe or idempotent.
- Write a parser that waits for a full head, enforces limits, and rejects ambiguous input.
- Decide where a message body ends, with `Content-Length` or chunked coding.
- Explain how a difference between two parsers causes request smuggling, and write the checks that stop it.
- Use conditional requests (`ETag`, `If-None-Match`) and the cache rules of RFC 9111.
- Keep one connection open for many requests, and close it at the right time.
- Read and set cookies with the attributes that matter for security.

## Before you start

### Prerequisites (skills)

- You can write Python functions, classes, and dataclasses.
- You know what a TCP connection is: an ordered stream of bytes with no message boundaries.
- You can use `curl` in a terminal.

### Setup

1. Make sure that Python 3.13 or newer is installed: `python3 --version`.
2. Go to the folder `project/`.
3. Run `make test`. The tests fail until you finish the tasks. The last line is `N passed, M failed`.
4. To try the finished server by hand, go to `solution/` and run `python3 server.py 8080`. In a second terminal, run `curl -i http://127.0.0.1:8080/`.
5. Run `make clean` to remove `__pycache__` folders.

The files in `project/`:

- `httpcore.py`: the parser, the framing rules, chunked coding, entity tags, and the response builder. Your tasks are here.
- `server.py`: the socket loop (given). One thread handles one connection.
- `tests/test_httpcore.py`: unit tests of the pure functions.
- `tests/test_server.py`: tests that send raw bytes to a real server on `127.0.0.1`.
- `tests/run.py`: the test runner that prints `N passed, M failed`.

## 1. The standards: which RFC says what

1. HTTP has one semantics document and several wire formats. RFC 9110 (STD 97) defines the meaning of methods, status codes, and header fields. RFC 9110 obsoletes RFC 7231, 7232, 7233, 7235, and RFC 2818, and parts of RFC 7230.
2. RFC 9111 (STD 98) defines caching. It obsoletes RFC 7234.
3. RFC 9112 (STD 99) defines how HTTP/1.1 writes a message as bytes. It obsoletes the message part of RFC 7230.
4. RFC 9113 (HTTP/2) and RFC 9114 (HTTP/3) carry the same semantics in other formats. A method, a status code, and a header field mean the same in all versions.
5. RFC 9112 has an update: RFC 9931 (March 2026). It adds rules for a client that sends data right after a `CONNECT` request, before the server answers.
6. Old RFC numbers (2616, 7230 to 7235) still appear in blog posts. Do not use them. They are obsolete.

## 2. Messages on the wire (RFC 9112)

1. HTTP/1.1 is a text protocol on a byte stream. A request is: a request line, header lines, an empty line, and an optional body. Each line ends with CR LF (the two bytes `\r\n`).

```
GET /a?x=1 HTTP/1.1\r\n
Host: example.test\r\n
Accept: text/html\r\n
\r\n
```

2. The request line has three parts, separated by one space each: the method, the request target, and the version.
3. A response has a status line (`HTTP/1.1 200 OK`), header lines, an empty line, and an optional body.
4. The receiver must find the end of the head before it acts. If the bytes `\r\n\r\n` are not in the buffer, the head is incomplete. The parser returns "need more data". It does not guess.
5. Header names are case-insensitive. The parser in this module changes them to lower case. Header values keep their case. The parser removes spaces and tabs at both ends of a value.
6. A header line has no space between the name and the colon. RFC 9112 says that a server must answer such a message with 400.
7. Old HTTP versions allowed a header value to continue on the next line that starts with a space (line folding). RFC 9112 forbids it in requests. A server must reject it or replace it with spaces. This module rejects it.
8. The `Host` header is mandatory in HTTP/1.1. A request with no `Host`, or with two `Host` headers, gets 400.
9. The request target has four forms. This module uses the origin form (`/path?query`) and the asterisk form (`*`, for `OPTIONS`).
10. A server must set limits. The tests use 2048 bytes for the target, 8192 bytes for the head, 50 header lines, and 65536 bytes for the body.

```python
def parse_head(buf, limits=Limits()):
    end = buf.find(b"\r\n\r\n")
    if end < 0:
        if len(buf) > limits.max_head:
            raise HttpError(431)
        return None
    ...
```

11. The status codes for limit errors are: 414 (target too long), 431 (header fields too large), 413 (body too large), 505 (version not supported).
12. A bare LF (a line end with no CR) is a special case. RFC 9112 lets a receiver accept it as a line end. A strict server rejects it, because two parsers that handle it in different ways can disagree about a message. This module rejects bare CR and bare LF.

## 3. Methods (RFC 9110, section 9)

1. A method names the action. The common methods are `GET`, `HEAD`, `POST`, `PUT`, `DELETE`, `OPTIONS`, `PATCH`, and `CONNECT`. Method names are case-sensitive. `PATCH` comes from RFC 5789, not RFC 9110.
2. A method is safe if it asks for no change on the server. `GET`, `HEAD`, `OPTIONS`, and `TRACE` are safe. A client can call a safe method with no risk.
3. A method is idempotent if many identical requests have the same effect as one. `PUT`, `DELETE`, and all safe methods are idempotent. `POST` and `PATCH` are not.
4. Idempotence decides whether a client can retry a request after a lost connection. A client can retry a `PUT`. It must not retry a `POST` with no extra protection, for example an idempotency key.
5. `GET` asks for a representation of a resource. A `GET` request has no meaning for its body, so do not send one.
6. `HEAD` is the same as `GET` with no response body. The headers must be those that `GET` would send, including `Content-Length`. The tests check this.
7. `POST` sends data for processing. `PUT` replaces the target resource with the body.
8. `OPTIONS` asks what the server supports. The server answers `405` with an `Allow` header for a method that it does not support on a resource. The `Allow` header is mandatory in a 405 response.
9. A server answers `501` when it does not know the method at all, and `405` when it knows the method but not for this resource.

## 4. Status codes (RFC 9110, section 15)

1. The first digit gives the class: 1xx informational, 2xx success, 3xx redirection, 4xx client error, 5xx server error.
2. Use the most exact code.

| Code | Meaning | Note |
|---|---|---|
| 200 | OK | The body has the representation. |
| 201 | Created | Send a `Location` header. |
| 204 | No Content | No body. |
| 206 | Partial Content | Answer to a range request. |
| 301, 308 | Moved permanently | 308 keeps the method. 301 lets a client change `POST` to `GET`. |
| 302, 307 | Found, temporary redirect | 307 keeps the method. |
| 304 | Not Modified | No body. The cached copy is good. |
| 400 | Bad Request | The message is not valid. |
| 401, 403 | Unauthorized, Forbidden | 401 means "not authenticated". It needs `WWW-Authenticate`. |
| 404, 405 | Not Found, Method Not Allowed | 405 needs `Allow`. |
| 412 | Precondition Failed | A condition such as `If-Match` is false. |
| 413, 414, 431 | Too large | Body, target, header fields. |
| 416 | Range Not Satisfiable | The range is outside the representation. |
| 421 | Misdirected Request | The server cannot answer for this host name. |
| 500, 502, 503, 504 | Server errors | 503 can carry `Retry-After`. |

3. RFC 9110 obsoletes RFC 7538, so the status code 308 is defined in RFC 9110 now.
4. A response with the code 1xx, 204, or 304 has no body. The server must not send `Content-Length` with a 1xx or 204. For 304 it may, but this module does not.
5. A `100 Continue` response answers a request that has `Expect: 100-continue`. The client waits for it before it sends a large body.

## 5. Header fields and content negotiation

1. A header field has a name and a value. Some fields allow a comma-separated list. For these fields, two lines with the same name are the same as one line with a joined value. `Set-Cookie` is an exception: never join it.
2. `Content-Type` names the media type of the body, for example `text/plain; charset=utf-8`.
3. Proactive negotiation: the client sends `Accept`, `Accept-Language`, or `Accept-Encoding`. The server picks a representation. A value can have a weight, for example `Accept: text/html, application/json;q=0.8`. The default weight is 1.
4. If the answer depends on a request header, the server must send `Vary` with the name of that header. A cache uses `Vary` as part of its key.
5. `Content-Encoding` says that the body has a compression, for example `gzip`. `Transfer-Encoding` is a property of the message in one connection. Do not mix them.
6. `Date`, `Last-Modified`, and `Expires` use one date format, the IMF-fixdate: `Sun, 06 Nov 1994 08:49:37 GMT`.
7. A server must not rely on the order of the header fields, except for the list order inside one field.

## 6. Where does the body end? Framing and request smuggling

1. HTTP/1.1 does not use message boundaries from TCP. The headers tell the receiver where the body ends. RFC 9112, section 6.3, has the rules. There are three cases:
   - `Transfer-Encoding: chunked`: the body is in chunks, and the last chunk ends it.
   - `Content-Length: N`: the body is N bytes.
   - Neither header, in a request: the body has length 0.
2. Request smuggling happens when two HTTP parsers, for example a proxy and a server, read the same bytes in different ways. They disagree where one request ends and the next starts. An attacker hides a second request in the body of the first one.
3. A classic shape is a request with both `Content-Length` and `Transfer-Encoding`. One parser uses the length. The other parser uses chunked coding.

```
POST / HTTP/1.1
Host: x
Content-Length: 4
Transfer-Encoding: chunked

0

GET /admin HTTP/1.1
Host: x
```

4. RFC 9112 says that a server may reject such a message, and that a message with both headers is a sign of an attack. This module always rejects it with 400 and closes the connection.
5. The other rules in `body_framing` stop the same problem:
   - Two `Content-Length` lines with different values: 400. Equal values are allowed.
   - A value that is not only ASCII digits (for example `+3`, `3, 3`, or a non-ASCII digit): 400. Python `int()` accepts `+3` and some non-ASCII digits, so test the string first.
   - A transfer coding other than `chunked` alone: 501.
   - `Transfer-Encoding` in an HTTP/1.0 request: 400.
6. A proxy and a server also disagree about bare LF, space before a colon, and line folding. This is why the parser rejects them.
7. After an error in framing, the server cannot trust where the next request starts. It must close the connection. The tests check that the connection closes.
8. The best defense is one strict parser at the edge, and the same strictness behind it. HTTP/2 and HTTP/3 use binary frames with explicit lengths, so this problem is much smaller there. A proxy that speaks HTTP/2 to the client and HTTP/1.1 to the server can still cause it, if it copies header values without a check.

## 7. Chunked coding (RFC 9112, section 7.1)

1. Chunked coding sends a body of unknown size. Each chunk is: the size in hexadecimal, an optional extension after `;`, CR LF, the data, CR LF. The last chunk has size 0. After it, optional trailer fields and an empty line end the body.

```
5\r\n
hello\r\n
6\r\n
 world\r\n
0\r\n
\r\n
```

2. The decoder must handle incomplete data. If the data stops in the middle of a chunk, it returns `None` and waits for more bytes. The test cuts the input at every position.
3. The decoder must check the size text. It accepts 1 to 8 hexadecimal digits only. Python `int(text, 16)` accepts `-1`, spaces, and `0x`, so use a regular expression first.
4. The decoder adds the sizes and checks the limit before it copies data. This stops a memory attack with huge chunks.
5. This module reads trailer fields and ignores them. A server must not use a trailer field in a decision about the message framing.
6. A response with a chunked body has no `Content-Length`. The server cannot send a chunked response to an HTTP/1.0 client.

```python
def encode_chunked(parts):
    out = bytearray()
    for part in parts:
        if part:
            out += f"{len(part):x}".encode("ascii") + b"\r\n" + part + b"\r\n"
    out += b"0\r\n\r\n"
    return bytes(out)
```

7. A chunk of size 0 in the middle is the end of the body. This is why the encoder must skip empty parts.

## 8. Persistent connections (RFC 9112, section 9)

1. A new TCP connection costs a round trip, and a TLS connection costs more. HTTP/1.1 keeps a connection open by default after a response. This is a persistent connection (keep-alive).
2. A client can send many requests on one connection. A client can also send the next request before the first response arrives (pipelining). Servers must answer in the order of the requests. Browsers do not use pipelining today. A server must still handle it. The tests send two requests in one write.
3. The rules in `keep_alive`:
   - HTTP/1.1: the connection stays open, unless a `Connection` header has the token `close`.
   - HTTP/1.0: the connection closes, unless the `Connection` header has the token `keep-alive`.
4. The `Connection` header lists hop-by-hop options. A server that wants to close sends `Connection: close` and then closes after the response.
5. A server must also close when it cannot trust the framing (section 6) and after an idle time. This module uses an idle time of 2 seconds.
6. The server must read the full body of a request before the next request, also when it rejects the request. The test `test_post_with_body_gets_405_and_connection_stays_in_sync` checks this. If the server did not read the body, the body bytes would become the next request.
7. A client that sends a large body can ask first: `Expect: 100-continue`. This module does not implement it.

## 9. Conditional requests and ETag (RFC 9110, section 13)

1. A validator is a value that changes when the representation changes. There are two: `Last-Modified` (a date) and `ETag` (an opaque quoted string).
2. A strong entity tag changes with every byte change. A weak entity tag starts with `W/` and means "equal in meaning". This module makes a strong tag: the first 16 hex digits of the SHA-256 hash of the body.

```python
def etag_for(body):
    return '"' + hashlib.sha256(body).hexdigest()[:16] + '"'
```

3. `If-None-Match` is for `GET` and `HEAD`. The client sends the tag that it has. If the tag still matches, the server answers `304 Not Modified` with no body. The client then uses its stored copy.
4. The comparison for `If-None-Match` is the weak comparison: the tags match if the quoted strings are equal, and the `W/` prefix is ignored. The value `*` matches any current representation.
5. A 304 response must send the `ETag` header again. It must not send a body.
6. `If-Match` and `If-Unmodified-Since` are for writes. If the condition is false, the server answers `412 Precondition Failed`. This is how a client avoids the lost update problem: two clients read, change, and write the same resource.
7. `If-Modified-Since` works with dates. If a request has `If-None-Match`, the server ignores `If-Modified-Since`.
8. A range request asks for a part of a representation: `Range: bytes=0-99`. The server answers `206 Partial Content` with `Content-Range: bytes 0-99/1000`. It answers `416` if the range is outside the data. `Accept-Ranges: bytes` tells clients that ranges work. `If-Range` makes a range request safe against a changed file.

## 10. Caching (RFC 9111)

1. A cache stores a response and reuses it for later requests. A shared cache (a CDN or a proxy) serves many users. A private cache (a browser) serves one user.
2. A stored response is fresh for a time. After that it is stale. A cache must check a stale response with the origin server before it uses it again. This check is a conditional request (section 9).
3. The main directives of the `Cache-Control` header:

| Directive | Meaning |
|---|---|
| `max-age=N` | The response is fresh for N seconds. |
| `s-maxage=N` | The same, for shared caches only. |
| `no-cache` | A cache can store the response, but it must check it before each reuse. |
| `no-store` | A cache must not store the response. Use it for secrets. |
| `private` | Only a private cache can store it. |
| `public` | A shared cache can store it. |
| `must-revalidate` | After it is stale, a cache must not serve it without a check. |
| `immutable` | The content never changes while it is fresh (RFC 8246). |
| `stale-while-revalidate=N` | A cache can serve a stale response for N seconds and refresh it in the background (RFC 5861). |

4. The name `no-cache` is confusing. It does not mean "do not store". It means "store, but check first".
5. If a response has no freshness information, a cache can compute a heuristic freshness from `Last-Modified`. Do not depend on it. Always send explicit `Cache-Control`.
6. A good default for files with a hash in the file name: `Cache-Control: public, max-age=31536000, immutable`. A good default for an HTML page that changes: `Cache-Control: no-cache` with an `ETag`.
7. The `Age` header tells how long a response was in a cache. The `Vary` header (section 5) extends the cache key.
8. A cache must not store a response to `POST`, unless it has explicit freshness and the rules allow it. In practice, treat `POST` as not cacheable.
9. A cache key includes the method and the target. A cache entry for a method that is not safe is invalidated when the unsafe request succeeds on the same target.

## 11. Cookies (RFC 6265 and its revision)

1. HTTP has no session. A cookie lets a server remember a client. The server sends `Set-Cookie`. The client sends the value back in the `Cookie` header on later requests to the same site.

```
Set-Cookie: sid=9f2c...; Path=/; Secure; HttpOnly; SameSite=Lax; Max-Age=3600
```

2. The current RFC is RFC 6265 (April 2011). On 2026-12-16 its revision, `draft-ietf-httpbis-rfc6265bis` (revision 22), is in the RFC Editor queue and is not yet an RFC. When it is published, it will obsolete RFC 6265. Browsers already follow most of its rules.
3. The attributes and their security meaning:

| Attribute | Meaning |
|---|---|
| `Secure` | Send the cookie only on HTTPS. |
| `HttpOnly` | JavaScript cannot read the cookie. This limits the damage of a cross-site scripting (XSS) bug. |
| `SameSite=Strict`, `Lax`, `None` | Controls whether the browser sends the cookie on cross-site requests. `None` needs `Secure`. |
| `Max-Age`, `Expires` | The lifetime. With neither, the cookie is a session cookie. |
| `Domain` | The cookie goes to the domain and all subdomains. Leave it out to limit the cookie to one host. |
| `Path` | A path prefix. It is not a security boundary. |

4. The revision defines `SameSite` in the standard. A cookie with no `SameSite` value gets the behavior of `Lax`.
5. The revision defines the name prefixes `__Secure-` and `__Host-`. A `__Host-` cookie must have `Secure`, `Path=/`, and no `Domain`. This binds the cookie to one host and stops a sibling subdomain from replacing it.
6. The revision limits the size of the name and value together to 4096 bytes. It limits an attribute value to 1024 bytes. It limits the lifetime to 400 days.
7. A server can send many `Set-Cookie` header lines in one response. Never join them with commas, because a date in `Expires` has a comma.
8. Do not store secrets or large data in a cookie. Store a random session identifier and keep the data on the server. A cookie travels with every request, so it costs bandwidth.
9. Check an anti-forgery token or use `SameSite` for every request that changes state. A cookie is sent by the browser automatically, and this is the cause of cross-site request forgery (CSRF).

## 12. Test a server without a library

1. Raw bytes are the best tool to test a protocol server. A library client hides errors, because it builds correct messages.
2. The test client in `tests/test_server.py` opens a TCP connection to `127.0.0.1`. It sends bytes, reads the response head, and reads the body by the framing rules.
3. Port 0 asks the kernel for a free port. The server reads the real port from `server_address`.
4. Send the request in small pieces to test the "incomplete" path of the parser.
5. After a request that must close the connection, read until `recv` returns an empty bytes object.
6. With `curl`, use `-v` to see the bytes, `--http1.1` to force the version, and `-H 'Transfer-Encoding: chunked' -d @file` to send a chunked body.

```
curl -v --http1.1 http://127.0.0.1:8080/
curl -i -H 'If-None-Match: "..."' http://127.0.0.1:8080/
curl -I http://127.0.0.1:8080/stream
```

## Project tasks

Each `TODO(n)` in `httpcore.py` matches the task with the same number. All functions are pure functions of bytes or strings, except `respond`, which reads a dictionary of resources.

1. `parse_head(buf, limits)`: find the end of the head, split lines, check the request line, version, target, and header lines. Return `(Request, bytes_used)` or `None`. Raise `HttpError` with 400, 414, 431, or 505. Hint: check the head size before you look for the end, so that a slow client cannot grow the buffer without limit.
2. `body_framing(request, limits)`: return `("none", 0)`, `("length", n)`, or `("chunked", None)`. Apply the smuggling rules of section 6.
3. `decode_chunked(buf, max_body)`: return `(body, bytes_used)` or `None`. Hint: loop, and return `None` whenever a part of the data is missing.
4. `encode_chunked(parts)`: build the chunks of section 7.
5. `etag_for(body)` and `if_none_match_hit(value, etag)`: the entity tag and the weak comparison.
6. `keep_alive(version, headers)`: the rules of section 8. Hint: a header can have a list of tokens.
7. `respond(request, resources)`: 404 for an unknown target, 405 with `Allow: GET, HEAD` for another method, 304 for a matching tag, 200 otherwise. A `chunked` resource returns its body in 3 or more `chunks`.
8. `serialize_response(response, head_only, keep)`: write the status line and headers. Use `Content-Length` for a fixed body. Use `Transfer-Encoding: chunked` for chunks. Send no body for HEAD, 204, and 304.

## Run the tests

```
cd solution && make test      # expected last line: 86 passed, 0 failed
cd project  && make test      # fails until the tasks are done
```

## Common mistakes

- Treating `recv` as one message. One `recv` can hold half a request or two requests.
- Using `int()` on `Content-Length` or on a chunk size. It accepts signs, spaces, underscores, and non-ASCII digits.
- Forgetting to read the body of a rejected request. The next request then starts in the wrong place.
- Sending a body with a 304 or a response to HEAD. The client then reads the body as the next response.
- Joining `Set-Cookie` lines with a comma.
- Using `no-cache` when you mean `no-store`.
- Comparing header names with a case-sensitive test.

## Going further

- Add `Range` support with `206`, `Content-Range`, and `416`.
- Add `Expect: 100-continue`.
- Add `Last-Modified` and `If-Modified-Since`, and make sure that `If-None-Match` wins.
- Add `Cache-Control` and `Vary: Accept-Encoding` with gzip, and test the cache key.

## Verification status

Run on 2026-12-16 with Python 3.13.5 on Linux, loopback only:

- `solution/`: `make test` gave `86 passed, 0 failed`.
- `project/`: `make test` builds and gave `8 passed, 78 failed`, exit code 2.
- The test folders of `project/` and `solution/` are the same (`diff -r` shows no difference).
- Python 3.15.3 (Docker image `python:3.15-slim`, no network, `solution/` only): the test runner gave `86 passed, 0 failed`.
- A real browser, a proxy, and a real smuggling test against a proxy: NOT RUN.

## Sources

- https://www.rfc-editor.org/info/rfc9110 : RFC 9110 is STD 97, June 2022, obsoletes RFC 7231, 7232, 7233, 7235, 7538, 2818; not obsoleted (checked 2026-12-16).
- https://www.rfc-editor.org/info/rfc9111 : RFC 9111 is part of STD 98, obsoletes RFC 7234 (checked 2026-12-16).
- https://www.rfc-editor.org/info/rfc9112 : RFC 9112 is STD 99, June 2022; updated by RFC 9931 (checked 2026-12-16).
- https://www.rfc-editor.org/info/rfc9931 : RFC 9931 (March 2026), optimistic protocol transitions, updates RFC 9112 section 8 (checked 2026-12-16).
- https://www.rfc-editor.org/info/rfc9113 : RFC 9113 obsoletes RFC 7540 and 8740 (checked 2026-12-16).
- https://www.rfc-editor.org/info/rfc9114 : RFC 9114 is HTTP/3, Proposed Standard, June 2022 (checked 2026-12-16).
- https://www.rfc-editor.org/info/rfc6265 : RFC 6265 is the cookie standard of April 2011, obsoletes RFC 2965, not obsoleted yet (checked 2026-12-16).
- https://datatracker.ietf.org/doc/draft-ietf-httpbis-rfc6265bis/ : the revision (revision 22) is in the RFC Editor queue; `SameSite`, `__Host-`, size limits 4096 and 1024, 400-day lifetime (checked 2026-12-16).
- Not confirmed on 2026-12-16 (from the author's knowledge): the exact text of RFC 9112 section 6.3 and 7.1, RFC 5789 (`PATCH`), RFC 8246 (`immutable`), RFC 5861 (`stale-while-revalidate`), and the number 429 (RFC 6585).
- Content without a source is the author's own design: the limits (2048, 8192, 50, 65536), the 2-second idle time, the entity tag format, and the test list.
