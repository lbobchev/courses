# File I/O in C: Streams, Binary Data and Error Handling

> **Level:** Beginner · **Time:** 5-7 hours · **Tested with:** ISO C23 with POSIX.1-2008 notes; GCC 14.2.0, glibc 2.41

## Before you start

- You can write C functions with pointers and sizes and compile with `gcc -std=c23 -Wall -Wextra -Wpedantic`.
- You can allocate and free heap memory with `malloc` and `free`.
- You can read a hex number such as `0x4a` and know that two hex digits are one byte.
- Recap: a function in C reports an error through its return value (a status, `nullptr`, `-1`, `EOF`). The global `errno` holds a code for the last failed system call. `strerror(errno)` turns it into text.


## What you will build
You build a hex dump tool in the style of `hexdump -C`. It reads a file in blocks of 16 bytes and prints the offset, the bytes in hex and the printable characters. You also write two helper functions that read a whole file into memory and write a buffer to a file, with full error checking. The tests use temporary files and in-memory streams, so they need no setup.


## What you will learn
- Open, read, write, seek and close files with the C stream API (`FILE *`).
- Choose between text mode and binary mode and between `fread` and `fgets`.
- Detect end of file and errors correctly, and not use `feof` as a loop test.
- Explain stdio buffering and use `fflush`, `setvbuf` and `fclose` correctly.
- Read and write whole files with error handling that keeps `errno`.
- Test file code with `tmpfile()` and temporary files.


### Setup
You need GCC 13 or newer (or Clang 18) and GNU Make.
```bash
cd project            # or: cd solution
make                  # builds ./demo
make test             # builds and runs tests/test_hexdump.c
make asan             # tests with AddressSanitizer + UBSan
make clean
./demo main.c         # dump a file (solution)
```



## 1. Streams and `FILE *`
- The C library gives files as streams. A stream is an object of type `FILE`. You hold a `FILE *`. You never look inside the struct.
- A stream wraps a file descriptor (on Linux) and adds a buffer in user memory. Buffered I/O makes small reads and writes fast, because one system call serves many calls.
- Three streams are open at program start: `stdin` (input), `stdout` (output), `stderr` (error output). They are in `<stdio.h>`.
- A stream has a position (the next byte to read or write), an error flag and an end-of-file flag.
- Header: `<stdio.h>`. Errors: `<errno.h>`. Text of errors: `<string.h>` (`strerror`) or `perror`.
- Source: https://en.cppreference.com/w/c/io


## 2. Opening and closing
```c
FILE *f = fopen("data.bin", "rb");
if (f == nullptr) {
    fprintf(stderr, "open failed: %s\n", strerror(errno));
    return -1;
}
/* ... use f ... */
if (fclose(f) != 0) {
    /* a buffered write may have failed */
}
```
- `fopen` returns `nullptr` on failure and sets `errno` (`ENOENT` no such file, `EACCES` no permission, `EISDIR`, `EMFILE` too many open files).
- Modes:

| Mode | Meaning |
|------|---------|
| `"r"` | read, the file must exist |
| `"w"` | write, create or empty the file |
| `"a"` | append, create if needed, all writes go to the end |
| `"r+"` | read and write, the file must exist |
| `"w+"` | read and write, create or empty |
| `"a+"` | read and append |
| add `b` | binary mode (`"rb"`, `"wb"`) |
| add `x` (C11) | with `w`: fail if the file exists (`"wx"`, `"wbx"`) |
- On Linux, text and binary mode behave the same. On Windows, text mode changes `\n` to `\r\n`, and treats byte `0x1A` as end of file. Always write `b` when you handle binary data. Your code then works on every system.
- A new file gets the permission bits `0666` minus the process `umask`. Use POSIX `open` with a mode argument if you need other permissions.
- Always check `fclose`. It writes the buffered data. A full disk or a network file system can fail at this point. A `fclose` error after `fwrite` means the data may be lost. `file_write_all` returns `false` in that case.
- Close each file you open on every path. Use a single cleanup point (`goto fail`) in functions with several exits, as `file_read_all` does.
- After `fclose` the `FILE *` is invalid. Do not use it.
- Source: https://en.cppreference.com/w/c/io/fopen and https://en.cppreference.com/w/c/io/fclose


## 3. Reading and writing bytes: `fread` and `fwrite`
```c
size_t fread(void *buf, size_t size, size_t count, FILE *stream);
size_t fwrite(const void *buf, size_t size, size_t count, FILE *stream);
```
- They transfer `count` items of `size` bytes. They return the number of complete items. A result below `count` means end of file or an error.
- Use `size = 1` and `count = number of bytes` to get a byte count and handle partial blocks:
```c
unsigned char bytes[16];
size_t n;
while ((n = fread(bytes, 1, sizeof bytes, in)) > 0) {
    /* use n bytes */
}
if (ferror(in)) {
    /* read error */
}
```
- The last block of a file is usually short. `n` can be 1 to 15 here. The hexdump function handles it with a `count` parameter.
- A short `fwrite` means an error (disk full, closed pipe). Check it.
- Items are raw bytes. Writing an `int` or a struct with `fwrite` stores the memory layout of your machine: byte order and padding. Do not use it as a file format. Write each field with fixed width and byte order.
- `fread` into a `char` buffer does not add a `'\0'`. Add it yourself if you want a string.
- Source: https://en.cppreference.com/w/c/io/fread and https://en.cppreference.com/w/c/io/fwrite


## 4. End of file and errors
- Two different flags: end of file (`feof`) and error (`ferror`). `fread` returns a short count for both. Test `ferror` after the loop to tell them apart.
- `feof(f)` is true only after a read tried to go past the end. It does not predict. This loop is wrong:
```c
while (!feof(f)) {          /* WRONG */
    n = fread(buf, 1, sizeof buf, f);
    process(buf, n);        /* runs once more with n == 0 after the last block */
}
```
  The right loop tests the result of the read call itself.
- `fgetc(f)`, `getc(f)` and `getchar()` return an `int`. The value is a byte (0 to 255) or the negative constant `EOF`. Store the result in an `int`. If you store it in a `char`, a byte `0xFF` looks like `EOF` on a platform with signed `char`, and on an unsigned `char` platform you never see `EOF`.
```c
int c;
while ((c = fgetc(f)) != EOF) {
    /* use (unsigned char)c */
}
```
- `clearerr(f)` clears both flags.
- `errno` is set by the failing call. Read it right away. Another call (even `fclose` or `printf`) can change it. In `hexdump_file` the function saves `errno` before `fclose` and restores it, so the caller sees the original cause.
- `perror("text")` prints `text: <message>` to `stderr`. `strerror(errno)` returns the message string. In threaded code use `strerror_r`.
- Source: https://en.cppreference.com/w/c/io/feof and https://en.cppreference.com/w/c/io/fgetc


## 5. Text I/O: `fgets`, `fputs`, `fprintf`
- `fgets(buf, size, f)` reads one line (up to `size - 1` characters, with the newline). It returns `nullptr` at end of file or on error.
- A line longer than the buffer is returned in parts. Test for a `'\n'` in the buffer to know whether the line was complete.
- `fputs(s, f)` writes a string without a newline. `puts(s)` writes to `stdout` with a newline.
- `fprintf(f, fmt, ...)` formats to a stream. It returns a negative value on error. `fscanf` reads formatted input. It is hard to use safely: prefer `fgets` plus `strtol`.
- C23 adds the `%b` conversion to `printf` for binary output (`printf("%b", 5)` prints `101`) and `%wN` / `%wfN` width conversions for `intN_t` types. Support depends on the C library version. glibc supports `%b` since 2.35. Check with a test before you rely on it (NOT checked here).
- `getline(&line, &cap, f)` (POSIX 2008, needs `#define _POSIX_C_SOURCE 200809L`) reads a line of any length into a buffer it allocates. You `free(line)` at the end.
- Source: https://en.cppreference.com/w/c/io/fgets and https://man7.org/linux/man-pages/man3/getline.3.html (not fetched)


## 6. Positioning: `fseek`, `ftell`, `rewind`
```c
fseek(f, 0, SEEK_END);     /* go to the end */
long size = ftell(f);      /* the position = the file size */
fseek(f, 0, SEEK_SET);     /* back to the start (same as rewind(f)) */
```
- `fseek(f, offset, whence)` with `SEEK_SET`, `SEEK_CUR`, `SEEK_END`. It returns 0 on success.
- `ftell` returns a `long`, or `-1` on error. On systems where `long` is 32 bits, files over 2 GiB fail. POSIX has `fseeko` and `ftello` with `off_t` (define `_FILE_OFFSET_BITS 64` on 32-bit systems).
- `fgetpos` and `fsetpos` save and restore a position with an opaque `fpos_t`.
- Pipes, terminals and sockets cannot seek. `fseek` fails. A function that reads a "whole file" through `fseek/ftell` fails on `/dev/stdin` and pipes. For these, read in a loop and grow a buffer (see "Going further").
- Standard C says that `SEEK_END` on a binary stream is not required to be supported. It works on every common system.
- When you switch between reading and writing on an update stream (`"r+"`), you must call `fflush` or a positioning function between the two.
- Source: https://en.cppreference.com/w/c/io/fseek


## 7. Buffering
- Streams are buffered. `stdout` to a terminal is line buffered. `stdout` to a file or pipe is fully buffered (about 4096 or 8192 bytes). `stderr` is unbuffered.
- `fflush(f)` writes the buffer of an output stream now. `fflush(nullptr)` flushes all output streams. Do not call `fflush` on an input stream (undefined in ISO C; glibc discards).
- `setvbuf(f, buf, mode, size)` sets the buffering (`_IOFBF`, `_IOLBF`, `_IONBF`). Call it before any other operation on the stream.
- If a program crashes, unflushed output is lost. A log that must survive a crash needs `fflush` after each line (or `stderr`).
- `fflush` moves data to the operating system. It does not force it to disk. For that, POSIX has `fsync(fileno(f))` (`<unistd.h>`).
- Mixing `printf` and `write(1, ...)` gives out-of-order output because of the buffer.
- Source: https://en.cppreference.com/w/c/io/setvbuf


## 8. Whole-file helpers and their traps
`file_read_all` in this module:
1. `fopen(path, "rb")`.
2. `fseek` to the end, `ftell` for the size, `fseek` back.
3. `malloc(size + 1)`, `fread`, set the extra byte to `'\0'`.
4. On any failure free the buffer, close the file and keep the first `errno`.
```c
unsigned char *file_read_all(const char *path, size_t *length)
{
    FILE *in = fopen(path, "rb");
    if (in == nullptr) {
        return nullptr;
    }
    unsigned char *data = nullptr;
    if (fseek(in, 0, SEEK_END) != 0) {
        goto fail;
    }
    long end = ftell(in);
    if (end < 0 || fseek(in, 0, SEEK_SET) != 0) {
        goto fail;
    }
    /* ... malloc, fread, terminate ... */
fail:
    free(data);
    int saved = errno;
    fclose(in);
    errno = saved;
    return nullptr;
}
```
- `goto fail` jumps forward past the declarations of `end` and `size`. C allows this for normal variables (they are not initialized when you jump). It is an error for variable length arrays. Code at the label may only use variables that were set before the first `goto`: here `data` and `in`. GCC can warn about such jumps with `-Wjump-misses-init`.
- Traps: a file can change between `ftell` and `fread`; the size can be 0 (a valid empty buffer: still allocate 1 byte); a huge file can exhaust memory (limit the size); `/proc` files report size 0 but have content.
- `file_write_all` returns `true` only if `fopen`, `fwrite` and `fclose` all succeed:
```c
bool file_write_all(const char *path, const void *data, size_t length)
{
    FILE *out = fopen(path, "wb");
    if (out == nullptr) {
        return false;
    }
    bool ok = fwrite(data, 1, length, out) == length;
    if (fclose(out) != 0) {
        ok = false;
    }
    return ok;
}
```
- Safe replace of a file: write to `path.tmp`, `fflush`, `fsync(fileno(f))`, `fclose`, then `rename("path.tmp", "path")`. `rename` is atomic on POSIX. A crash leaves either the old or the new file, never a half file.
- Source: https://en.cppreference.com/w/c/io/remove and https://en.cppreference.com/w/c/io/rename (not fetched)


## 9. Files that tests can use safely
- `tmpfile()` creates an unnamed temporary file opened with `"wb+"`. It is removed when closed or when the program ends. Tests use it as input and output streams.
- A named temporary file needs `remove(path)` at the end. In POSIX use `mkstemp` for a safe unique name (never `tmpnam`, which is a race).
- A test must clean up. A test that leaves files behind makes the next run depend on the last one.
- On Linux, `fmemopen` (POSIX 2008) gives a stream on a memory buffer. It needs `_POSIX_C_SOURCE 200809L`. It is very useful for tests.
- Source: https://en.cppreference.com/w/c/io/tmpfile and https://man7.org/linux/man-pages/man3/fmemopen.3.html (not fetched)


## 10. The hex dump format
```
00000000  48 65 6c 6c 6f 2c 20 43  21 0a                    |Hello, C!.      |
```
- 8 hex digits for the offset (`%08lx`), two spaces, 16 byte slots of `"%02x "`, an extra space after the 8th slot, one more space, then `|`, the 16 characters, `|`.
- A missing byte in the last line is three spaces in the hex area and one space in the text area. Every line has the same width (78 characters).
- A printable character is printed as is. Others (including `\n`, `\0`) become `.`. Use `isprint` with a value that is an `unsigned char`. The module uses `unsigned char` for the buffer, so there is no sign problem.
- Splitting the work into a pure function (`hexdump_format_line`) that formats one line into a buffer, a stream function and a file function is the key design. The pure function is easy to test with exact strings. The stream function is tested with `tmpfile`.
- Offset type: `unsigned long` is 64 bits on Linux x86-64 but 32 bits on Windows and 32-bit systems. For files over 4 GiB there, use `uint64_t` and `PRIx64`.
- Source: https://en.cppreference.com/w/c/string/byte/isprint


## 11. Return conventions and error reporting
- Choose one convention and use it everywhere in a module. This module uses: functions that return a pointer give `nullptr` on failure; functions that perform an action return `0` for success and `-1` for failure, or `bool`.
- Keep `errno` as the cause. Do not overwrite it between the failure and your return.
- The program `main` prints one message `program: path: reason` and exits with a non-zero status. It does not print from library functions: a library does not know where to report.
- `[[nodiscard]]` on each function that can fail makes the compiler warn about a missing check.
- Do not call `exit` inside a library function.
- Write errors to `stderr`, data to `stdout`. This lets a user pipe the data and still see the errors.


## 12. Security notes
- A path from a user can contain `..` or a symbolic link. Do not open it with more rights than the user has.
- A check followed by an open ("does it exist? then open it") is a race (TOCTOU). Open and handle the error instead. Use `"wx"` to create a file only if it does not exist.
- Do not use `tmpnam`, `tempnam` or `mktemp`. Use `tmpfile` or `mkstemp`.
- Sensitive data in a buffer: wipe it with `memset_explicit` (C23) after use.
- A file with unexpected size can exhaust memory. Put a limit before `malloc(size)`.


## Coming from another language
- Python: `open(path, "rb").read()` does `file_read_all`. The `with` block closes the file for you. In C you close on every path.
- Java: `File.ReadAllBytes`, `try-with-resources`, `using`. In C there are no exceptions: you check each return value.
- Go: `os.ReadFile` and `defer f.Close()` are close to the C pattern with a cleanup label.
- Node.js: `fs.readFileSync(path)`. The C stream API is the same idea, but you manage the buffer.


## Project tasks
1. `hexdump_format_line` (`TODO(1)`). Format one line exactly as in section 10. Hints: build the line in a local buffer with `snprintf` and a position counter, then copy it to `buf` with `snprintf` so the result is cut safely; add the extra space after slot 7; use `' '` for the text of missing bytes. Tests: a full line, a short line, a one-byte line, and a too-small output buffer (the return value stays 78).
2. `hexdump_stream` (`TODO(2)`). Loop with `fread`, print each line plus a newline, keep the offset. Hints: the result of `fread` is the byte count of the block; test `ferror` at the end. Tests: a 40-byte input (3 lines), an empty input, binary bytes (`0`, `\n`, `\r`, `0x1A`), and a stream that cannot be read.
3. `hexdump_file` (`TODO(3)`). Open, dump, close. Hints: return `-1` and keep `errno` when `fopen` fails; save and restore `errno` around `fclose`. Tests: a real temporary file; a missing file gives `-1` and `ENOENT`.
4. `file_read_all` (`TODO(4)`). Read a whole file into a heap buffer with a trailing `'\0'`. Hints: `fseek`/`ftell`; free on failure. Tests: a file with a zero byte and `0xFF`, an empty file, a missing file (`nullptr` and `ENOENT`). Run `make asan` to find leaks.
5. `file_write_all` (`TODO(5)`). Write a buffer and check `fwrite` and `fclose`. Tests: write and read back with `file_read_all`, an empty write, and a path in a missing directory (`false`).


## Run the tests
```bash
cd solution
make test      # expect: 64 passed, 0 failed
make asan      # expect: 64 passed, 0 failed
```
In `project/` the tests fail until you finish the tasks (`18 passed, 30 failed`).


## Common mistakes
- You loop with `while (!feof(f))` and process the last block twice.
- You store the result of `fgetc` in a `char`.
- You forget the `b` in the mode and the code breaks on Windows.
- You ignore the result of `fclose` after writing.
- You use `fread(buf, sizeof buf, 1, f)` and cannot tell how many bytes a short block holds. Use `size = 1`.
- You call `strerror(errno)` after other calls that changed `errno`.
- You write a struct with `fwrite` and read it on another machine.
- You leave a temporary file behind when a test fails.


## Going further
- Write `file_read_all_stream(FILE *in, size_t *length)` that reads from any stream (a pipe, `stdin`) by growing the buffer with `realloc` (use the vector idea).
- Add `-s OFFSET` and `-n LENGTH` options to the tool with `fseek` and a count.
- Write `file_replace_atomic(path, data, length)` with a temporary file, `fsync` and `rename`. Test that a failed write leaves the old file.
- Use `fmemopen` to rewrite the stream tests without temporary files.


## Verification status
Run on 2026-12-14 with GCC 14.2.0 and Valgrind (Debian, glibc 2.41):
- `cd solution && make test`: `64 passed, 0 failed`; no warnings with `-std=c23 -Wall -Wextra -Wpedantic`.
- `cd solution && make asan`: `64 passed, 0 failed`; no sanitizer report.
- `cd solution && valgrind -q --leak-check=full ./demo main.c`: no errors, no leaks.
- `./demo` on a small text file prints the expected line; `./demo nofile` prints `No such file or directory` and exits with 1.
- `cd project && make test` and `make asan`: build with no errors; tests fail as designed (`18 passed, 30 failed`).
- `diff -r solution/tests project/tests`: identical.
- NOT RUN: Clang build, Windows text mode, a 32-bit build, a file over 2 GiB.
- NOT CHECKED against a source: the `%b` and `%wN` printf conversions and their glibc versions, the exact text of the standard about `SEEK_END` on binary streams, the `fflush` on input streams note.


## Sources
Checked with WebFetch on 2026-12-14:
- https://en.cppreference.com/w/c/23: the C23 library and language items (the `%b` item is NOT in the part I checked).
Checked by running the code: all behaviors in the tests (partial reads, `ENOENT`, empty files, `fclose` checks) with glibc 2.41.
Listed, not fetched (treat as unchecked):
- https://en.cppreference.com/w/c/io
- https://en.cppreference.com/w/c/io/fopen
- https://en.cppreference.com/w/c/io/fclose
- https://en.cppreference.com/w/c/io/fread
- https://en.cppreference.com/w/c/io/fwrite
- https://en.cppreference.com/w/c/io/feof
- https://en.cppreference.com/w/c/io/fgetc
- https://en.cppreference.com/w/c/io/fgets
- https://en.cppreference.com/w/c/io/fseek
- https://en.cppreference.com/w/c/io/setvbuf
- https://en.cppreference.com/w/c/io/tmpfile
- https://en.cppreference.com/w/c/string/byte/isprint
- https://man7.org/linux/man-pages/man3/getline.3.html
- https://man7.org/linux/man-pages/man3/fmemopen.3.html
My own design: the function set, the line format details, the tests.

Content without a source is the author's own design.
