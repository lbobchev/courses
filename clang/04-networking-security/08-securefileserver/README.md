# A Secure File Server in C: Safe Paths with openat2 and No TOCTOU

> **Level:** Advanced · **Time:** 6-8 hours · **Tested with:** ISO C23 (`-std=c23`) on Linux 5.6 or newer (for `openat2`), GCC 14.2, glibc 2.41, Linux 6.12, and curl

> This lab is for authorized, local use only.

> The tests send path-traversal requests to a server that runs on `127.0.0.1` on your own computer. Use these requests only against your own lab server, or against systems where you have written permission to test.

## What you will build

A small HTTP file server that serves files from one directory (the sandbox) and never leaves it. You write the URL decoder and the function that opens a file below the sandbox directory. The function uses `openat2` with `RESOLVE_BENEATH` on Linux, and a fallback that walks the path one component at a time. The server asks for the open result, decides between 403 and 404, and reads the file through the file descriptor that it opened. The tests attack the server with `../` paths, encoded dots, and symlinks that point outside.

## What you will learn

- Explain path traversal and why a check on a path string is not enough.
- Explain a time-of-check to time-of-use (TOCTOU) race and remove it by opening once and using the file descriptor.
- Use a directory file descriptor with `openat`, and use `openat2` with `RESOLVE_BENEATH`.
- Write a URL decoder that rejects bad escapes and encoded NUL bytes.
- Choose between HTTP status 400, 403, 404, and 501 for each failure.
- Test a network server on the loopback address with `curl` and a shell script.

## Before you start

### Skills you need

- You can write C with `struct`, pointers, and error handling by return code and `errno`.
- You know the basic TCP server calls (`socket`, `bind`, `listen`, `accept`, `recv`, `send`). A recap is in section 2.
- You know what a file descriptor is and what a symbolic link is.
- You can read an HTTP request line such as `GET /index.html HTTP/1.1`.

### Setup

1. Install the tools. You need `gcc` 14 or newer, GNU `make`, `curl`, a POSIX shell, and Linux 5.6 or newer. The fallback path also works on older kernels, and the tests run it on every system. No Internet is needed. All tests use `127.0.0.1`.
   ```
   cd project
   make test      # builds, starts the server on a free port, attacks it; fails until the tasks are done
   make           # builds ./secure_server
   make asan
   make clean
   ```
2. Run the server by hand:
   ```
   mkdir -p box && echo hello > box/index.html
   ./secure_server 8080 box            # listens on 127.0.0.1:8080
   curl --path-as-is http://127.0.0.1:8080/index.html
   curl --path-as-is http://127.0.0.1:8080/../etc/passwd    # 403
   ./secure_server 0 box fallback      # port 0: the system picks a port, the server prints it
   ```
3. The server prints `listening on port N (openat2)` or `(fallback)` when it is ready. The Makefile uses `-D_GNU_SOURCE`. The hardening flags (`-fstack-protector-strong`, `-D_FORTIFY_SOURCE=3`, PIE, full RELRO, non-executable stack) are on.

**How to read the theory sections.** Each section ends with a Source line. Sources are listed, not re-read for this module. Behavior that the tests showed is marked "observed". Things not tested are marked "not confirmed".

## 1. Path traversal
1. A file server maps a URL path to a file path: `/docs/a.txt` becomes `<sandbox>/docs/a.txt`. The attacker controls the URL.
2. Path traversal (CWE-22) uses `..` to leave the sandbox: `/../../etc/passwd` becomes `<sandbox>/../../etc/passwd`, and the kernel resolves it to `/etc/passwd`.
3. The attacker has more tools: percent-encoding (`%2e%2e` is `..`), double encoding (`%252e`), a mix of slashes, and symbolic links (symlinks) that exist inside the sandbox and point outside.
4. Many clients (a browser, `curl` without `--path-as-is`) remove `..` before they send. The server cannot trust that. A hand-made client sends what it likes.
5. The defense must work at the point where the kernel opens the file, and not on a string that you looked at earlier.
6. Rule: decode the URL one time, then treat the result as untrusted input.
Source: https://cwe.mitre.org/data/definitions/22.html (CWE-22) ; https://owasp.org/www-community/attacks/Path_Traversal .

## 2. Recap: a small TCP server
1. `socket(AF_INET, SOCK_STREAM, 0)` makes a socket. `bind` gives it an address. `listen` makes it passive. `accept` returns a new descriptor for each client.
2. `recv` can return less than you asked. A request can arrive in pieces. Read until you see the blank line `\r\n\r\n`, up to a size limit.
3. `send` can also write less than asked. Loop until all bytes are written. Use `MSG_NOSIGNAL` so a closed peer gives an error and not a `SIGPIPE` signal.
4. Bind to `127.0.0.1` for a lab server. Port 0 asks the kernel for a free port, and `getsockname` tells you which one.
5. This server handles one client at a time, with a 2 second receive time-out (`SO_RCVTIMEO`). It uses `epoll` only to wait for new connections. A slow client can block others for up to 2 seconds. This is a known limit of the design, see "Going further".
```c
struct sockaddr_in addr = {.sin_family = AF_INET, .sin_port = htons(port)};
addr.sin_addr.s_addr = htonl(INADDR_LOOPBACK);
bind(fd, (struct sockaddr *)&addr, sizeof addr);
```
Source: https://man7.org/linux/man-pages/man2/bind.2.html ; https://man7.org/linux/man-pages/man2/send.2.html ; https://man7.org/linux/man-pages/man7/socket.7.html (`SO_RCVTIMEO`).

## 3. The wrong way: check, then open
1. A common first design is: build a path string, check it with `realpath`, then open a second (different) string. The check and the use do not see the same thing.
2. A time-of-check to time-of-use (TOCTOU) race (CWE-367) is a gap between the check and the use. In the gap, another process can change the file system, for example swap a normal file for a symlink that points outside.
3. A check on a string, for example `strstr(path, "..")`, is also wrong. It rejects a valid name such as `a..b` and misses encoded forms and symlinks.
4. `realpath` followed by `open(path)` is still racy. The result of `realpath` is a string. The kernel resolves the string again at `open`, and the file system can be different at that time.
5. `stat(path)` followed by `open(path)` has the same problem. Use `fstat(fd)` on the descriptor that you opened.
6. The fix: let the kernel do the check and the open in one step, and then work only with the descriptor.
```c
/* wrong: two separate lookups of the same string */
if (is_safe_path(path)) {
    stat(full_path, &st);
    fd = open(full_path, O_RDONLY);
}
```
Source: https://cwe.mitre.org/data/definitions/367.html (CWE-367) ; https://man7.org/linux/man-pages/man3/realpath.3.html (notes on races).

## 4. Open the sandbox once: a directory descriptor
1. Open the sandbox directory one time at start-up: `open(dir, O_RDONLY | O_DIRECTORY | O_CLOEXEC)`. Keep the descriptor.
2. All later opens are relative to this descriptor: `openat(dirfd, "docs/a.txt", O_RDONLY)`. The path is resolved from the directory object, not from the name `dir`.
3. If somebody renames or replaces the sandbox directory later, the descriptor still points to the original directory. This closes a whole class of races.
4. `openat` alone does not stop `..` or symlinks. `openat(dirfd, "../x")` still walks up. You must add a rule for the path walk. That is the job of the next two sections.
5. `O_CLOEXEC` closes the descriptor at `exec`. Use it on every descriptor in a server.
```c
sandbox_fd = open(argv[2], O_RDONLY | O_DIRECTORY | O_CLOEXEC);
int fd = openat(sandbox_fd, "docs/a.txt", O_RDONLY | O_CLOEXEC);
```
Source: https://man7.org/linux/man-pages/man2/openat.2.html (the section on why `openat` exists, "rationale for openat").

## 5. openat2 and RESOLVE_BENEATH
1. `openat2` (Linux 5.6, glibc has no wrapper at the time of writing; call it with `syscall(SYS_openat2, ...)`) takes a `struct open_how` with `flags`, `mode`, and `resolve`.
2. `RESOLVE_BENEATH` rejects any resolution that leaves the directory of `dirfd`. This covers `..`, an absolute path, and an absolute symlink. A failure returns `EXDEV`.
3. `RESOLVE_NO_MAGICLINKS` rejects the special links in `/proc/<pid>/fd` and similar. `RESOLVE_NO_SYMLINKS` rejects every symlink in the path.
4. A symlink inside the sandbox that points to another place inside the sandbox is allowed by `RESOLVE_BENEATH`. With `O_NOFOLLOW`, a symlink as the last component is still refused (`ELOOP`).
5. Because the kernel does the walk and the checks in one system call, there is no gap for a race. A move of a directory during the walk cannot move the walk outside: the kernel tracks it.
6. The header is `<linux/openat2.h>` and the syscall number is `SYS_openat2` from `<sys/syscall.h>`.
```c
struct open_how how = {
    .flags = O_RDONLY | O_CLOEXEC | O_NOFOLLOW,
    .resolve = RESOLVE_BENEATH | RESOLVE_NO_MAGICLINKS,
};
int fd = (int)syscall(SYS_openat2, dirfd, rel, &how, sizeof how);
```
7. Observed: on Linux 6.12 the test shows `../secret.txt` fails with `EXDEV`.
Source: https://man7.org/linux/man-pages/man2/openat2.2.html . Existence of a glibc wrapper in 2.41: not confirmed.

## 6. The fallback: walk one component at a time
1. `openat2` can be missing: an old kernel returns `ENOSYS`, and some sandboxes (seccomp filters) return `EPERM`. The server needs a documented fallback.
2. The fallback splits the relative path at `/`. For each component it calls `openat(cur, part, O_RDONLY | O_CLOEXEC | O_NOFOLLOW)` and uses the new descriptor as the next `cur`.
3. `O_NOFOLLOW` makes `openat` fail if the component is a symlink. `O_DIRECTORY` for all components except the last makes sure that a middle component is a directory.
4. A component `..` is refused at once with `EXDEV`. A `.` or an empty component (from `//`) is skipped.
5. Each component is opened relative to the descriptor of the previous one, so a swap of a directory for a symlink in the middle is also caught by `O_NOFOLLOW`.
6. The fallback is stricter than `openat2`: it refuses every symlink, also those that stay inside the sandbox. This is a safe difference. Write it in your documentation.
7. Close each intermediate descriptor. Keep `errno` from the failed `openat` and restore it after `close`.
```c
int fd = openat(cur, part, O_RDONLY | O_CLOEXEC | O_NOFOLLOW | (next ? O_DIRECTORY : 0));
int saved = errno;
close(cur);
if (fd < 0) { errno = saved; return -1; }
cur = fd;
```
8. The server picks the path at start-up. `openat2_available()` makes a test call. The command line word `fallback` forces the fallback, so the tests run both paths on any system.
Source: https://man7.org/linux/man-pages/man2/openat.2.html (`O_NOFOLLOW`, `O_DIRECTORY`).

## 7. URL decoding
1. A URL path can contain `%XX`, where `XX` is a hex byte. Hex digits can be upper or lower case.
2. Decode exactly one time. Decoding twice turns `%252e` into `.` and opens a hole.
3. Reject a `%` that is not followed by two hex digits.
4. Reject `%00`. A NUL byte ends a C string early, so `index.html%00.png` would pass a check for `.png` and open `index.html`. A file name cannot contain NUL, so a refusal is correct.
5. Reject output that does not fit in the buffer. Do not truncate.
6. Do the decode before the path walk. The kernel then sees the final bytes, and the walk rules apply to them. `%2e%2e` becomes `..` and is refused by section 5 or 6.
7. Remove the query string (`?x=1`) and the fragment (`#x`) before you decode. A `%3f` must stay a literal `?` in a file name, so cut at the raw `?`.
```c
int hi = hex_value(in[i + 1]);
int lo = hi < 0 ? -1 : hex_value(in[i + 2]);
if (hi < 0 || lo < 0)
    return -1;
```
8. Check `in[i + 1]` only after `in[i]` is a `%`. If `in[i + 1]` is the terminator, `hex_value` returns -1 and the loop does not read past it. `in[i + 2]` is read only when `in[i + 1]` is a hex digit.
Source: https://www.rfc-editor.org/rfc/rfc3986#section-2.1 (percent-encoding) ; https://cwe.mitre.org/data/definitions/158.html (CWE-158, null byte injection).

## 8. Use the descriptor, not the path
1. After a successful open, call `fstat(fd, &st)`. Do not call `stat(path)`. The descriptor refers to the exact object that you opened.
2. Check `S_ISREG(st.st_mode)`. A directory, a device, or a FIFO (a named pipe) must not be served. A read on a FIFO can block the server for ever.
3. Check the size before you allocate. This server refuses files above 16 MiB with status 413. A better design streams the file in chunks. See "Going further".
4. Read in a loop until you have `st_size` bytes. `read` can return less.
5. Open with `O_NONBLOCK` if a FIFO or device could appear in the sandbox and you want to refuse it without blocking. This module relies on `O_RDONLY` and the `fstat` check, and the sandbox holds regular files only. Not tested with a FIFO.
6. Send the `Content-Length` of the bytes that you read, and not the size from an earlier call.
```c
struct stat st;
if (fstat(fd, &st) < 0 || !S_ISREG(st.st_mode)) {
    close(fd);
    send_error(client, 404, "Not Found");
    return;
}
```
Source: https://man7.org/linux/man-pages/man2/fstat.2.html ; https://man7.org/linux/man-pages/man7/fifo.7.html .

## 9. Which status code
1. 400 Bad Request: the request line or the URL encoding is wrong (`%zz`, `%00`, no leading `/`).
2. 403 Forbidden: the request tries to leave the sandbox, or the file is a symlink that is refused. The open failed with `EXDEV`, `ELOOP`, `EACCES`, or `EPERM`.
3. 404 Not Found: the file does not exist, or it is not a regular file.
4. 413 Content Too Large: the file is above the size limit.
5. 501 Not Implemented: a method other than `GET`.
6. 500 Internal Server Error: an error of the server, for example out of memory.
7. A server should not leak facts. Some designs return 404 for both "outside" and "missing", so that an outsider cannot learn which paths exist. This module returns 403 for a blocked path so that you can see the difference in the tests.
8. Log the blocked request, with control characters replaced by `?` so that a request cannot forge log lines (log injection, CWE-117).
```c
bool denied = err == EXDEV || err == ELOOP || err == EACCES || err == EPERM;
```
Source: https://www.rfc-editor.org/rfc/rfc9110#section-15 (status codes) ; https://cwe.mitre.org/data/definitions/117.html (CWE-117).

## 10. Format strings and log lines
1. `printf(msg)` with data from the network is a format-string bug: `%n` and `%s` in the data read or write memory. Always write `printf("%s", msg)`.
2. This server builds each log line with `vsnprintf` into a fixed buffer. It uses a format that the program writes, and the request path is an argument.
3. `vsnprintf` truncates. A long path is cut in the log, and the program stays safe.
4. Replace bytes below 0x20 and 0x7f in the text before you print it.
5. Compile with `-Wformat -Wformat-security` (included in `-Wall` and the hardening flags of this module) so that the compiler finds a bad call.
```c
vsnprintf(text, sizeof text, fmt, args);
for (char *p = text; *p; p++)
    if ((unsigned char)*p < 0x20 || *p == 0x7f)
        *p = '?';
```
Source: https://cwe.mitre.org/data/definitions/134.html (CWE-134) ; https://gcc.gnu.org/onlinedocs/gcc/Warning-Options.html (`-Wformat-security`).

## 11. Bounded input from the network
1. Every buffer has a limit. The request buffer is 8192 bytes. `recv` never writes past it, and the code adds the terminator by hand.
2. `sscanf` with `%15s`, `%2047s`, and `%15s` limits each token. The buffer sizes are one more than the width.
3. Search for the end of the headers with `strstr` only on a terminated buffer. The buffer is terminated after each `recv`.
4. A request without `\r\n\r\n` before the limit or the time-out is answered with 400.
5. Do not allocate memory from a number that the client sends. Here the size comes from `fstat` of a file you opened, and is limited.
6. A long request line (more than 2047 bytes in the path) fails the `sscanf` and returns 400.
```c
if (sscanf(req, "%15s %2047s %15s", method, target, version) != 3 ||
    strncmp(version, "HTTP/1.", 7) != 0) {
    send_error(client, 400, "Bad Request");
    return;
}
```
Source: https://en.cppreference.com/w/c/io/fscanf ; https://www.rfc-editor.org/rfc/rfc9112#section-3 (request line).

## 12. Hardening the build
1. The Makefile uses `-O2 -fstack-protector-strong -D_FORTIFY_SOURCE=3 -fPIE`, and links with `-pie -Wl,-z,relro,-z,now -Wl,-z,noexecstack`.
2. The compile line uses `-std=c23 -D_GNU_SOURCE`. Strict ISO mode hides POSIX and Linux names such as `openat2`-related flags, `accept4`, and `O_CLOEXEC`, so the feature macro is needed.
3. Build instructions belong in the Makefile and not in a block comment in the source. A `/* ... */` comment that ends a line with a backslash can trigger `-Wcomment`, and the information gets old. This project has no such comment.
4. `make asan` runs the same tests with AddressSanitizer and UBSan.
5. Observed: the build has no warnings with `-Wall -Wextra -Wpedantic`.
6. A hardened build does not remove the need for the checks above. It limits the damage of a bug that is left.
Source: https://gcc.gnu.org/onlinedocs/gcc/Instrumentation-Options.html ; https://man7.org/linux/man-pages/man7/feature_test_macros.7.html .

## 13. Testing a network server on one computer
1. Start the server in the background on `127.0.0.1` with port 0. Read the real port from the first log line, with a time-out of 5 seconds.
2. Use `curl` with `--path-as-is`, so that it sends `/../secret.txt` as it is. Use `-o /dev/null -w '%{http_code}'` to read only the status.
3. Build a fixture in `mktemp -d`: a `box` directory with files, a secret file next to it, and three symlinks (a relative link to the secret, a link to `/etc/passwd`, and a link to `..`).
4. Check the status and the body of a normal request, and check that the secret text never appears in any response.
5. Check that the server still works after the attacks.
6. Run the whole suite twice: once with `openat2` and once with `fallback`.
7. Kill the server in a `trap` handler, so that a failed test does not leave a process.
8. The server suite in `tests/run.sh` runs 24 checks in each mode, plus one usage check. Each mode covers: normal files, nested file, content type, a 300000-byte file, query string, 404 for missing and for a directory, 403 for `..` in four forms, 403 for the three symlinks, 400 for `%zz` and `%00`, 501 for `POST`.
Source: https://curl.se/docs/manpage.html (`--path-as-is`, `-w`) ; https://man7.org/linux/man-pages/man1/mktemp.1.html .

## 14. What this server still does not do
1. It does not stream files. A 16 MiB file is read into memory.
2. It handles one client at a time. A slow client can wait up to 2 seconds.
3. It has no `HEAD`, `Range`, `Content-Type` for all file types, or `Keep-Alive`.
4. It has no TLS and no authentication.
5. It does not protect against a local user who can write into the sandbox and has the same rights as the server. With `RESOLVE_BENEATH` that user cannot make the server read outside, but can change the files inside.
6. `openat2` does not stop hard links to files outside, if the sandbox and the target are on one file system and the attacker can create a hard link. Sandbox directories must not be writable by untrusted users. Not tested.
Source: author's analysis. https://man7.org/linux/man-pages/man2/link.2.html (hard links).

## Coming from another language

- Python: `os.path.realpath` plus `open` has the same race. Python 3 has `os.open(path, flags, dir_fd=fd)` for the `openat` pattern.
- Go: `os.Root` (Go 1.24) opens files below a directory with checks of the same kind.
- Java: `Path.toRealPath()` has the same problem. Compare `Files.newByteChannel` with `LinkOption.NOFOLLOW_LINKS`.

## Project tasks

1. `url_decode` in `pathutil.c`: decode `%XX` (both cases of hex), reject a bad escape, `%00`, and output that does not fit. Tests: 11 unit checks and the 400 tests of the server.
2. `open_beneath` in `pathutil.c`: reject `dirfd < 0`, null, empty, or absolute paths with `EINVAL`. If `allow_openat2` is true, call `sys_openat2` with `RESOLVE_BENEATH | RESOLVE_NO_MAGICLINKS`. Use `open_walk` when the call fails with `ENOSYS`. Tests: unit tests for both paths.
3. `open_walk` in `pathutil.c`: the component walk of section 6. Return `EXDEV` for `..`. Hint: `strtok_r` splits the copy of the path. Tests: the same unit tests with `allow_openat2` set to false, and the `fallback` suite.
4. In `secure_server.c`, `serve_file`: map `EXDEV`, `ELOOP`, `EACCES`, and `EPERM` to 403. Every other error is 404. Tests: the 403 and 404 checks.
After the four tasks, read `serve_file` and `handle_client` once. Find the places where the server could still use a path string after the open.

## Run the tests

```
cd solution
make test
```
Expected result for `solution/`: the unit test prints `49 passed, 0 failed`, and the whole run ends with `97 passed, 0 failed`. Exit code 0. `make asan` gives the same counts. In `project/` before you start, the build works and the run ends with failures (`48 passed, 49 failed` at the time of writing).

## Common mistakes

- Check `realpath(path)` and then open `path`. The two lookups are not the same.
- Use `stat(path)` after `open`. Use `fstat(fd)`.
- Decode the URL twice, or decode after the safety check.
- Forget that `%00` ends a C string.
- Forget to close the intermediate descriptors in the path walk, and leak one descriptor per request.
- Close the client socket in two places. In this server `main` closes it after `handle_client` returns, so the handler must not close it.
- Trust `curl` to send what you typed. Without `--path-as-is`, `curl` removes the dots.

## Going further

- Stream the file with `sendfile` and remove the size limit.
- Handle clients with `epoll` in non-blocking mode, with one state struct for each client.
- Add `HEAD` and `If-Modified-Since`.
- Add `RESOLVE_NO_XDEV` and compare the results on a mount point.
- Run the server in a minimal sandbox with `chroot` or Landlock, so a bug in the code cannot read other files. Landlock details: not confirmed in this module.

## Verification status

Re-run on 2026-12-16 with GCC 14.2, GNU Make 4.4 and curl on this machine:
- `cd solution && make test`: unit test `49 passed, 0 failed`, full run `97 passed, 0 failed`. Exit code 0. PASSED.
- `cd solution && make clean`: run after the test.
- NOT RUN: `make asan` (not repeated in this run), `project/` tests (not repeated in this run), and `clang` builds (needs clang). The result that the author recorded stays in the list below.

Author's record:

Run on 2026-12-15 with GCC 14.2, curl, and Linux 6.12 on Debian (x86-64):
- `cd solution && make test`: unit test `49 passed, 0 failed`, full run `97 passed, 0 failed`, for the `openat2` path and the `fallback` path. No compiler warnings with `-std=c23 -Wall -Wextra -Wpedantic`. No server process was left.
- `cd solution && make asan`: `49 passed, 0 failed` and `97 passed, 0 failed`.
- `cd project && make test`: builds, ends with `48 passed, 49 failed` as expected.
- NOT RUN: Linux older than 5.6 (real `ENOSYS` from `openat2`), a seccomp filter that returns `EPERM`, a FIFO in the sandbox, an active race (a second process that swaps files during the open), clang 19 builds.
- Not confirmed: a glibc wrapper for `openat2` in glibc 2.41.

## Sources

Sources listed, not re-read for this module. Statements marked "not confirmed" were not checked.
- https://man7.org/linux/man-pages/man2/openat2.2.html , https://man7.org/linux/man-pages/man2/openat.2.html , https://man7.org/linux/man-pages/man2/fstat.2.html , https://man7.org/linux/man-pages/man3/realpath.3.html (file system calls)
- https://man7.org/linux/man-pages/man2/bind.2.html , https://man7.org/linux/man-pages/man2/send.2.html , https://man7.org/linux/man-pages/man7/socket.7.html (sockets)
- https://www.rfc-editor.org/rfc/rfc3986 , https://www.rfc-editor.org/rfc/rfc9110 , https://www.rfc-editor.org/rfc/rfc9112 (URL and HTTP)
- https://cwe.mitre.org/data/definitions/22.html , /367.html , /158.html , /117.html , /134.html (weakness types)
- https://owasp.org/www-community/attacks/Path_Traversal (overview)
- https://curl.se/docs/manpage.html (`--path-as-is`)
- https://gcc.gnu.org/onlinedocs/gcc/Warning-Options.html , https://gcc.gnu.org/onlinedocs/gcc/Instrumentation-Options.html (flags)
Content that is the author's own design: the server, the path functions, and the tests.
Content without a source is the author's own design.
