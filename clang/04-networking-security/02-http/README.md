# HTTP/1.1 in C: Parse Requests and Serve Files Safely

> **Level:** Intermediate · **Time:** 6-8 hours · **Tested with:** ISO C23 (`-std=c23`) on Linux, GCC 14.2 and glibc 2.41 (POSIX.1-2008)

## What you will build

A small web server for static files. It reads HTTP/1.1 requests from a socket and parses them with a strict parser. It answers `GET` and `HEAD` with files from one root directory. The server supports keep-alive connections and returns the correct error codes. It refuses path traversal and symbolic links that leave the root. The tests run the parser as a unit test. Then they start the real server on `127.0.0.1` and send raw requests to it.

## What you will learn

- Describe the layout of an HTTP/1.1 request and response, byte for byte.
- Write a parser that works on a partial buffer and says "incomplete" until the full header arrives.
- Reject bad input with the right status code (400, 414, 431, 505) and keep size limits on every field.
- Decode percent-encoded paths and stop `..` traversal, encoded traversal, and NUL bytes.
- Serve files inside a root directory, and refuse symbolic links that point outside it.
- Keep a connection open for more than one request, and close it when the rules say so.
- Test a network server with raw bytes on the loopback address.

## Before you start

### Prerequisites (skills)

- You can write C functions with pointers, `struct`, `enum`, and `switch`.
- You can work with `char` buffers and the functions `memchr`, `memcpy`, `strcmp`, `snprintf`.
- You know what a TCP socket is: a reliable byte stream. A short recap is in the theory outline, section 1.
- You can open and read a file with `open`, `read`, `fstat`, and `close`.
- You can use a shell and read `man` pages.

### Setup

You need `gcc` 14 or newer (or `clang` 19 or newer), `make`, and `bash`. Linux only. No Internet is needed. The tests use `127.0.0.1` only.

1. Open a terminal and go to the project folder.

   ```
   cd project
   make test      # builds and runs the unit tests and the end-to-end tests; fails until the tasks are done
   make           # builds ./http_server
   make asan      # same tests with AddressSanitizer and UndefinedBehaviorSanitizer
   make clean
   ```

2. To try the server by hand, open two terminals.

   In terminal 1, create the root folder and start the server.

   ```
   mkdir -p www && echo '<h1>hi</h1>' > www/index.html
   ./http_server www 127.0.0.1 8080     # terminal 1
   ```

   In terminal 2, send a request with `curl`.

   ```
   curl -i http://127.0.0.1:8080/       # terminal 2
   ```

The finished code is in `solution/`. The Makefile uses `-D_GNU_SOURCE` because `-std=c23` hides some POSIX and Linux names (`memmem`, `MSG_NOSIGNAL`, `strcasecmp`) from the system headers unless you ask for them.

The files: `http.c` (parser and helpers, no I/O), `server.c` (one connection: read, parse, answer), `net.c` (socket helpers, given), `http_server.c` (`main`, given), `tests/test_http.c` (unit tests), `tests/rawclient.c` (a test client that sends raw bytes from standard input), `tests/run.sh` (end-to-end tests).

## 1. Recap: a socket is a byte stream

1. TCP gives you an ordered stream of bytes. It has no message boundaries. One `send` of 100 bytes can arrive as 3 `recv` calls of 40, 40, and 20 bytes. Two requests can also arrive in one `recv`.
2. A server loop is `socket`, `bind`, `listen`, then `accept` for each client. `accept` returns a new file descriptor for that client. `recv` returns 0 when the peer closes, and -1 with `errno` set on error.
3. Always loop on `send` until all bytes are written, and retry on `EINTR`. Use `MSG_NOSIGNAL` so that a closed peer gives `EPIPE` and not the signal `SIGPIPE`, which ends the process.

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

4. The consequence for HTTP: the server must keep a buffer. It appends every `recv` to the buffer. After each append, it asks the parser "is the request complete?"

## 2. The shape of an HTTP/1.1 message

1. HTTP is a text protocol on top of a byte stream. A request is: a request line, zero or more header lines, an empty line, and an optional body. Every line ends with the two bytes CR LF (`\r\n`).

```
GET /index.html HTTP/1.1\r\n
Host: localhost:8080\r\n
User-Agent: curl/8.14\r\n
\r\n
```

2. The request line has three fields split by single spaces: method, target, version. For example: `GET /index.html HTTP/1.1`.
3. A response has a status line (`HTTP/1.1 200 OK`), headers, the empty line, and the body.

```
HTTP/1.1 200 OK\r\n
Content-Type: text/plain; charset=utf-8\r\n
Content-Length: 11\r\n
Connection: close\r\n
\r\n
hello text\n
```

4. The end of the header block is the four bytes `\r\n\r\n`. Before you see them, the request is incomplete. The module uses a fixed limit `HTTP_MAX_HEADER` of 8192 bytes for the whole header block.
5. Header names are case-insensitive (`Host`, `host`, and `hOsT` are the same). Header values are not changed by the parser. The only exception is that spaces and tabs at both ends are not part of the value.
6. The body length comes from `Content-Length`. Other framing (`Transfer-Encoding: chunked`) is a large topic. This server rejects it with 400. It also rejects any request that has a body, because it serves only `GET` and `HEAD`.
7. HTTP/1.1 requires a `Host` header. HTTP/1.0 does not.
8. The standard is RFC 9112 (message syntax) and RFC 9110 (semantics). This module follows a strict subset.

## 3. Status codes this server uses

1. A status code has three digits. 2xx means success. 4xx means the client made an error. 5xx means the server cannot do the work.

| Code | Reason | When the server sends it |
|---|---|---|
| 200 | OK | The file was found and is sent |
| 400 | Bad Request | Syntax error, missing `Host` in HTTP/1.1, a body, an unsafe path |
| 403 | Forbidden | The file exists but the process may not read it |
| 404 | Not Found | No such file, or the file is outside the root |
| 405 | Method Not Allowed | A known method that the server does not do (`POST`); send `Allow: GET, HEAD` |
| 414 | URI Too Long | The target is `HTTP_MAX_TARGET` bytes or more |
| 431 | Request Header Fields Too Large | The header block is over the limit |
| 501 | Not Implemented | An unknown method |
| 505 | HTTP Version Not Supported | A major version other than 1, or a minor version other than 0 and 1 |

2. The reason phrase is only for people. A client must use the number.
3. An error response has a small HTML body and the correct `Content-Length`. The client then knows where it ends.
4. After a syntax error, the server does not know where the next request starts. So it sends the error with `Connection: close` and closes. The module does this for every parse error and for 400 in general.

## 4. Design: a parser that does no I/O

1. Keep parsing and I/O apart. `http_parse_request(buf, len, &req)` looks at bytes that are already in memory and returns a result. It never calls `recv`. This is easy to test: the unit tests call it with strings.
2. The result is an enum, not a bool, because the caller needs the reason.

```c
typedef enum {
    HTTP_PARSE_OK,
    HTTP_PARSE_INCOMPLETE,
    HTTP_PARSE_BAD_REQUEST,
    HTTP_PARSE_URI_TOO_LONG,
    HTTP_PARSE_HEADER_TOO_LARGE,
    HTTP_PARSE_VERSION,
} http_parse_result;
```

3. `http_status_for(result)` maps the enum to a status code. The mapping is in one place.
4. The request struct holds copies in fixed arrays (`method[8]`, `target[1024]`), not pointers into the receive buffer. The server moves the buffer after each request (`memmove`), so pointers into it would break.
5. The parser returns `HTTP_PARSE_OK` and sets `header_len`, the number of bytes the header block used. The server removes exactly these bytes and keeps the rest. The rest can be the start of the next request (pipelining).
6. Zero the struct at the start: `*req = (http_request){ .header_len = head };`. In C23 you can also write `= {}` for an all-zero value.

## 5. Find the end of the header block

1. Search for `\r\n\r\n` in the first `len` bytes. If it is not there and `len >= HTTP_MAX_HEADER`, the header is too large: return `HTTP_PARSE_HEADER_TOO_LARGE`. If it is not there and the buffer has room, return `HTTP_PARSE_INCOMPLETE`.

```c
static const char *find_crlf2(const char *buf, size_t len)
{
    for (size_t i = 0; i + 3 < len; i++)
        if (buf[i] == '\r' && buf[i + 1] == '\n' && buf[i + 2] == '\r' && buf[i + 3] == '\n')
            return buf + i;
    return nullptr;
}
```

2. Note the loop condition `i + 3 < len`. It stops before the read of `buf[i + 3]` can go past the end. Write `i + 3 < len` and not `i < len - 3`. If `len` is less than 3, the second form wraps around, because `size_t` is unsigned.
3. The unit test `test_parse_incomplete` feeds every prefix of a valid request. Each prefix must give `INCOMPLETE`. This one test catches most off-by-one errors.
4. Reject NUL bytes in the header block (`memchr(buf, '\0', head)`). Many C string functions stop at NUL. So a NUL can hide data from one check and show it to another.
5. Make sure that the buffer you pass is not treated as a C string. `recv` does not add a terminating NUL. Use functions with lengths: `memchr`, `memcmp`, `memmem`, `strncmp` with a count.

## 6. Parse the request line (TODO 1)

1. Find the first space with `memchr`. Everything before it is the method. Check the length (1 to 7 here, because `method[8]` holds the NUL). Check that each character is an upper-case letter.
2. Find the second space. Everything between is the target. Check the length against `HTTP_MAX_TARGET`. If it is too long, return `HTTP_PARSE_URI_TOO_LONG` (414), not 400. The test for 414 sends a target of 1024 bytes.
3. Check the target: it must start with `/` (origin-form). Every byte must be above 0x20 and not 0x7F. A space or control character in a target is a syntax error.
4. The rest is the version. It must be exactly 8 characters `HTTP/d.d`. If it has another shape (`HTTPS/1.1`, `HTTP/x.y`), return 400. If the shape is right but the numbers are not 1.0 or 1.1, return 505.

```c
if (vlen != 8 || strncmp(v, "HTTP/", 5) != 0 || !isdigit((unsigned char)v[5]) ||
    v[6] != '.' || !isdigit((unsigned char)v[7]))
    return HTTP_PARSE_BAD_REQUEST;
if (v[5] != '1' || (v[7] != '0' && v[7] != '1'))
    return HTTP_PARSE_VERSION;
req->version_minor = v[7] - '0';
```

5. Always cast to `unsigned char` before `isdigit`, `isupper`, or `isalnum`. These functions take an `int` that is `EOF` or an `unsigned char` value. A `char` with a negative value is undefined behavior.
6. Copy with `memcpy` and a known length, then write the NUL yourself. Check the length first. `strcpy` and `strncpy` are the wrong tools for this.
7. Be strict. Two spaces, a leading space, a lower-case method, or a missing version are all 400. A lenient parser is a security problem when two programs read the same bytes in different ways. For example, a proxy and your server can disagree. This is the base of request smuggling.

## 7. Parse header lines (TODO 2)

1. Split each line at the first colon. The part before the colon is the name. It must not be empty and must hold only token characters: letters, digits, and ``!#$%&'*+-.^_`|~``. A name with a space (`Bad Name`) is an error.
2. The value is what follows the colon, without leading and trailing spaces and tabs.
3. Reject a line that starts with a space or tab. That is an old "obsolete line folding" form. RFC 9112 says a server must reject it or replace it. The module rejects it.
4. Reject a bare `\n` or `\r` inside a line. The test `Host: a\nX: y` has a bare LF. Some parsers accept LF as a line end. If your server and the proxy before it disagree, an attacker can hide a header. Accept only `\r\n`.
5. Handle only the headers that the server needs. Ignore the others: `Host`, `Connection`, `Content-Length`, `Transfer-Encoding`.

```c
if (equals_ci(line, nlen, "host")) {
    if (vlen == 0)
        return HTTP_PARSE_BAD_REQUEST;
    req->has_host = true;
}
```

6. `Connection` holds a comma-separated list of tokens: `Connection: TE, close`. Search the list for the token `close` and for `keep-alive`, ignoring case. Do not use `strstr(value, "close")`. It also matches `enclosed`.
7. `Content-Length` is a number of 1 to 9 decimal digits. Do not use `atoi` or `strtol` here. `atoi` has no error report. `strtol` accepts a sign, leading spaces, and `0x`. Write a loop that accepts digits only. Limit the length to 9 digits so that the value cannot overflow. A negative value (`-1`) and `12x` must give 400.

```c
size_t value = 0;
for (size_t i = 0; i < vlen; i++) {
    if (!isdigit((unsigned char)v[i]))
        return HTTP_PARSE_BAD_REQUEST;
    value = value * 10 + (size_t)(v[i] - '0');
}
```

8. Any `Transfer-Encoding` header is rejected. If a request has both `Content-Length` and `Transfer-Encoding`, servers can disagree on where the body ends. This is the classic smuggling case. The simplest safe answer for a file server is 400.
9. After the loop: an HTTP/1.1 request without `Host` is 400.

## 8. Keep-alive rules (TODO 8)

1. In HTTP/1.0 the default is: close after the response. In HTTP/1.1 the default is: keep the connection open.
2. `Connection: close` always means close. `Connection: keep-alive` in HTTP/1.0 means keep open.

```c
bool http_should_keep_alive(const http_request *req)
{
    if (req->connection_close)
        return false;
    if (req->version_minor == 1)
        return true;
    return req->connection_keep_alive;
}
```

3. The response must say what the server does: `Connection: close` or `Connection: keep-alive`. The module always writes it.
4. A keep-alive server needs limits. Otherwise one client can hold a slot forever. This server has a read timeout of 5 seconds (`SO_RCVTIMEO`). It serves at most 100 requests per connection.
5. The server handles one connection at a time. A slow client blocks the others for up to 5 seconds. A concurrent design (one process or thread per client) fixes this. The single loop keeps the code small here.

## 9. Percent-decoding (TODO 3)

1. A URL can hold bytes as `%XX`, where XX is two hex digits. `%20` is a space. `%2e` is a dot.
2. Decode once, and only once, and before you check the path. If you check first and decode later, `%2e%2e/` passes the check and then becomes `../`. If you decode twice, `%252e` becomes `%2e` and then `.`. One decode is the rule.
3. The function returns the decoded length, or -1 for: a `%` without two hex digits, an encoded NUL (`%00`), or an output that does not fit.

```c
int http_url_decode(const char *in, size_t in_len, char *out, size_t out_size)
{
    size_t o = 0;
    for (size_t i = 0; i < in_len; i++) {
        char c = in[i];
        if (c == '%') {
            if (i + 2 >= in_len)
                return -1;
            int hi = hex_value(in[i + 1]);
            int lo = hex_value(in[i + 2]);
            if (hi < 0 || lo < 0)
                return -1;
            c = (char)(hi * 16 + lo);
            if (c == '\0')
                return -1;
            i += 2;
        }
        if (o + 1 >= out_size)
            return -1;
        out[o++] = c;
    }
    out[o] = '\0';
    return (int)o;
}
```

4. Look at the bound `i + 2 >= in_len`. For `"/%4"` with `in_len` 3 and `i` at 1, `1 + 2 >= 3` is true. So the function returns -1 and never reads `in[3]`.
5. The `+` is a space only in HTML form data (query strings). In a path it is a plain plus. The test `"/a+b"` checks this.
6. Reject an encoded NUL. A NUL in the path ends a C string early. For example, `/hello.txt%00.png` would be `/hello.txt` for `open`, but the check on the extension would see `.png`.
7. Cut the query string and the fragment (`?...`, `#...`) before you decode. `strcspn(target, "?#")` gives the length of the path part.

## 10. Safe paths (TODO 4)

1. The goal: the URL must not leave the root directory. Path traversal is `GET /../../etc/passwd`.
2. A good check works on the decoded path, by segments. Split at `/`. Reject a segment that is exactly `..`. Accept `..b`, `b..`, `...`, and `.hidden`. These are normal names.
3. Also reject control characters (below 0x20, and 0x7F) and the backslash. The backslash is a separator on some systems.

```c
bool http_path_is_safe(const char *path)
{
    if (path[0] != '/')
        return false;
    size_t seg_len = 0;
    for (const char *p = path + 1;; p++) {
        unsigned char c = (unsigned char)*p;
        if (c == '/' || c == '\0') {
            if (seg_len == 2 && p[-2] == '.' && p[-1] == '.')
                return false;
            seg_len = 0;
            if (c == '\0')
                return true;
            continue;
        }
        if (c < 0x20 || c == 0x7F || c == '\\')
            return false;
        seg_len++;
    }
}
```

4. This check is the first layer. It is not enough. A symbolic link inside the root can point anywhere, and the text check does not see it. The second layer is in section 12.
5. Do not try to "clean" a bad path (remove `../`). Cleaning has many bypasses (`....//`). Reject it.

## 11. Build the response

1. `http_format_head` writes the status line and the headers into a buffer with `snprintf`. It returns the length, or 0 if the buffer is too small.

```c
int n = snprintf(buf, size,
                 "HTTP/1.1 %d %s\r\n"
                 "Content-Type: %s\r\n"
                 "Content-Length: %zu\r\n"
                 "Connection: %s\r\n"
                 "%s"
                 "\r\n",
                 status, http_reason(status), content_type, content_length,
                 keep_alive ? "keep-alive" : "close", extra_headers ? extra_headers : "");
if (n < 0 || (size_t)n >= size)
    return 0;
return (size_t)n;
```

2. `snprintf` returns the length it would have written. A result `>= size` means the output was cut. Always test for it.
3. `%zu` is the format for `size_t`.
4. The `Content-Length` must be exact. If it is too small, the client reads part of the body as the next response. If it is too large, the client waits.
5. The MIME type comes from the file extension (TODO 5). Find the last `.` in the last path segment. A dot in a directory name does not count. For example, `/dir.d/noext` has no extension. Compare with `strcasecmp`. An unknown extension gives `application/octet-stream`. Text types carry `charset=utf-8`.
6. Never put user input in a header value without a check. A CR or LF in a value splits the response. This is header injection. This server writes only fixed text and file-derived types, so it is safe by construction. The parser rejects CR and LF in the request, so they cannot appear in `target`.
7. For `HEAD`, send the same headers as for `GET`, including the `Content-Length` of the file. Send no body.

## 12. Serve files: the root directory and symbolic links (TODO 7)

1. Resolve the root once with `realpath(root, root_real)`. Join `root_real` and the decoded path. Resolve the result with `realpath` again. `realpath` removes `.` and `..`, and it follows every symbolic link.
2. Accept the result only if it starts with `root_real`. The next character must be `/` or the end of the string. The second part matters. `/srv/www2/x` starts with `/srv/www` as text, but it is another directory.

```c
size_t rl = strlen(root_real);
if (strncmp(resolved, root_real, rl) != 0 || (resolved[rl] != '/' && resolved[rl] != '\0'))
    return false;
```

3. If `realpath` fails (the file does not exist), the answer is 404. A link that leaves the root is also 404, not 403. The client learns nothing about files outside the root.
4. Open the resolved path with `O_RDONLY | O_NOFOLLOW | O_CLOEXEC`. `O_NOFOLLOW` makes `open` fail if the last part is a link. `O_CLOEXEC` closes the descriptor on `exec`.
5. Use `fstat` on the open descriptor, not `stat` on the path. Check `S_ISREG`. A directory or a device must not be sent. `fstat` on the descriptor looks at the file you really opened.
6. Be honest about the limit. There is a gap between `realpath` and `open`. Another process with write access to the root could swap a directory for a link in between. This is a time-of-check to time-of-use (TOCTOU) race. For a server whose root only the administrator can write, the risk is small. A full fix uses `openat2` with `RESOLVE_BENEATH` on Linux, or `openat` with `O_NOFOLLOW` one segment at a time. The fix is a "Going further" task.
7. A path that ends with `/` gets `index.html` added. For example, `/sub/` serves `sub/index.html`.
8. `errno == EACCES` after `open` is 403. Every other failure is 404.

## 13. The connection loop (given, read it)

1. The loop reads until the parser says OK or an error. Then it answers. If the connection is keep-alive, it removes the used bytes and parses again.

```c
while ((pr = http_parse_request(buf, have, &req)) == HTTP_PARSE_INCOMPLETE) {
    ssize_t n = recv(fd, buf + have, sizeof buf - have, 0);
    if (n < 0 && errno == EINTR)
        continue;
    if (n <= 0)
        return n == 0 ? 0 : -1;
    have += (size_t)n;
}
```

2. The size of the buffer is `HTTP_MAX_HEADER`. When it is full and no `\r\n\r\n` has come, the parser returns `HEADER_TOO_LARGE`. So the loop never calls `recv` with a size of 0.
3. After an answer, `memmove(buf, buf + req.header_len, have - req.header_len)` keeps the bytes of a pipelined next request. The `memmove` is correct here because source and destination overlap.
4. The test sends a request in 5-byte pieces with 40 ms pauses. It shows that the loop handles partial reads.
5. A read timeout turns a stalled client into `recv` returning -1 with `EAGAIN`. The server closes the connection. Without it, a client that connects and sends nothing blocks the server for ever. This is the "slowloris" problem.
6. Send files in chunks of 16 KiB: `read` into a buffer, then `net_send_all`. Do not read a whole file into memory. A large file would use large memory per request.

## 14. Test a network server

1. Test in two layers. Unit tests call the parser and helpers with strings. They are fast and exact. End-to-end tests start the real server and talk to it.
2. Listen on `127.0.0.1` and port 0. The kernel picks a free port. The server prints `listening on port N`, and the script reads it from the log. This avoids a clash with another program on a fixed port.
3. `tests/rawclient.c` sends exactly the bytes that come from standard input. `curl` is not good for this: it refuses to send a bad request. Raw bytes let you test `GARBAGE`, a missing `Host`, and `Content-Length: -1`.

```
printf 'GET / HTTP/1.1\r\nHost: x\r\nConnection: close\r\n\r\n' | ./rawclient 127.0.0.1 "$port"
```

4. Always set a timeout on the test client (`timeout 10`). Then a server bug fails the test and does not hang it. Kill the server in a `trap` on exit, so that no process stays.
5. Do the attack tests with a real secret outside the root. Check that the secret text never appears in any response.

## 15. Security summary

1. Limit every size: header block, target, number of requests, time to read.
2. Parse strictly. Reject what you do not understand with a 4xx. Do not guess.
3. Decode once, then check. Never check first.
4. Check the real file (after `realpath`), not only the text of the path.
5. Do not log raw request bytes to a terminal without care. A client can send escape sequences. This server logs the method and the target only after the parser accepts them. The parser rejects control characters in the target.
6. Return the same 404 for "missing" and "outside the root". Do not tell the client which one it was.
7. Run the server as a user with the least rights, and with a root directory that holds only public files.
8. This server is a teaching server. For production, use a tested server (nginx, Apache, Caddy) behind TLS.

## Coming from another language

In Java, Python, or JavaScript, a library such as `HttpServer`, `http.server`, or `http` reads the socket. It parses the request and gives you an object with `method`, `path`, and `headers`. In C you do all of that with byte buffers. The big change is that you must handle partial reads, length limits, and the missing NUL yourself. A string is a pointer plus a length that you keep in your head.

## Project tasks

1. **Request line.** Goal: finish `parse_request_line` in `http.c`. Hints: `memchr` for the spaces, copy with `memcpy`, return `HTTP_PARSE_URI_TOO_LONG` for a long target and `HTTP_PARSE_VERSION` for a wrong version number. Tests: bad request lines, long URI, `HTTP/2.0`, `HTTP/1.2`, a NUL byte, and the end-to-end 400, 414, and 505 responses.
2. **Header lines.** Goal: finish `parse_header_line`. Hints: use the given `is_token_char`, `equals_ci`, and `list_has_token`. Tests: case-insensitive names, `Content-Length` cases (`-1`, `12x`, too long), `Transfer-Encoding`, an empty `Host`, line folding, and a bare LF.
3. **Percent-decoding.** Goal: write `http_url_decode`. Hints: use the given `hex_value`. Tests: `%20`, `%2e%2E`, `+`, `%00`, `%zz`, a truncated escape, and the exact output-size limit.
4. **Safe path.** Goal: write `http_path_is_safe`. Hints: work by segments. Tests: accepted names such as `..b` and `.../`, rejected `..` segments, control characters, backslash, and a path without a leading slash.
5. **MIME type.** Goal: write `http_mime_type`. Hints: a table of extension and type, `strrchr`, `strcasecmp`. Tests: the table, upper-case extensions, no extension, a dot in a directory name, and `.html.bak`.
6. **Response head.** Goal: write `http_format_head`. Hints: one `snprintf`, test the return value. Tests: the exact bytes of a 200 and a 405 head, and a buffer that is too small.
7. **Root check.** Goal: write `resolve_in_root` in `server.c`. Hints: `realpath`, then the prefix check with the next character. Tests: a normal file, a directory index, a symbolic link to a file outside the root, and a symbolic link to a directory outside the root. Both must give 404, and the secret must not appear.
8. **Keep-alive.** Goal: write `http_should_keep_alive`. Tests: HTTP/1.0 default, `Connection: keep-alive`, `Connection: Close`, and two requests on one connection.

## Run the tests

```
cd solution && make test
```

Expected result for `solution/`: `176 passed, 0 failed` (138 unit checks and 38 end-to-end checks). The 403 check is skipped when you run as root. In `project/`, the starter builds with no warning. The tests fail until you finish the tasks.

## Common mistakes

- Treat the receive buffer as a C string. `recv` does not add a NUL.
- Decode the URL after the safety check, or decode twice.
- Use `strstr` for header values (`close` matches `enclosed`), or `atoi` for `Content-Length`.
- Compare the root prefix without the next character, so that `/srv/www2` passes for `/srv/www`.
- Use `stat` on the path and then `open` the path. The file can change between the two calls. Use `fstat` on the descriptor.
- Forget that two requests can arrive in one `recv`, and drop the second one.
- Send a wrong `Content-Length`, so that the client hangs or reads the next response wrongly.

## Going further

- Add `Range` requests (`206 Partial Content`) for a single range, with tests.
- Close the TOCTOU gap: open the root once with `open(root, O_DIRECTORY)` and use `openat2` with `RESOLVE_BENEATH`.
- Handle each connection in a child process (`fork`) so that a slow client does not block others.
- Add `If-Modified-Since` and `Last-Modified`, and answer 304.

## Verification status

Run on 2026-12-15 with GCC 14.2.0, Linux (Debian, glibc 2.41), loopback only:

- `solution/`: `make test` gave `176 passed, 0 failed` (138 from `test_http`, 38 end-to-end). `make asan` gave the same result. No `http_server` process stayed after the tests.
- `project/`: `make test` builds with 0 warnings. It gives `84 passed, 54 failed` in the unit tests and `88 passed, 88 failed` in total, exit code 2.
- clang 19: NOT RUN for this module.
- A real browser, `curl` against the server, TLS, and any external network: NOT RUN.

## Sources

Sources listed, not re-read for this module. Facts come from the author's knowledge and from running the tests.

- https://www.rfc-editor.org/rfc/rfc9112 : HTTP/1.1 message syntax, line folding, `Transfer-Encoding` (not confirmed in detail).
- https://www.rfc-editor.org/rfc/rfc9110 : HTTP semantics, status codes, methods (not confirmed in detail).
- https://man7.org/linux/man-pages/man3/realpath.3.html : `realpath`.
- https://man7.org/linux/man-pages/man2/open.2.html : `O_NOFOLLOW`, `O_CLOEXEC`.
- https://man7.org/linux/man-pages/man2/openat2.2.html : `RESOLVE_BENEATH`.
- https://man7.org/linux/man-pages/man2/send.2.html : `MSG_NOSIGNAL`.
- https://man7.org/linux/man-pages/man7/socket.7.html : `SO_RCVTIMEO`.
- https://man7.org/linux/man-pages/man3/isalnum.3.html : the `unsigned char` rule for `ctype` functions.
- https://en.cppreference.com/w/c/language/attributes/maybe_unused : `[[maybe_unused]]` (used in `project/`).
- https://cwe.mitre.org/data/definitions/22.html : path traversal (CWE-22).
- https://cwe.mitre.org/data/definitions/367.html : TOCTOU (CWE-367).
- Not from a source: the module design, the limits (8192, 1024, 100, 5 seconds), and the test list.

Content without a source is the author's own design.
