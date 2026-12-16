# Course spec: C, part B (folders clang/03-embedded and clang/04-networking-security)
Read STANDARD.md first. Course root: /home/lbobc/dev/courses/clang. Only touch 03-embedded/ and 04-networking-security/.

Target: ISO C23. Flags: `-std=c23 -Wall -Wextra -Wpedantic -g` unless a module needs otherwise (documented in NOTES.md).
Each project/ and solution/ has a Makefile with `all`, `test`, `clean` (+ `asan` where the code runs on the host).
Test command: `make test` (self-contained C tests with a tiny CHECK macro, or tests/run.sh; prints "N passed, M failed"; exit != 0 on failure).
Network tests: start the server on 127.0.0.1 with port 0 or a fixed high port, talk to it with a small C or shell client (no internet), kill it after.

Modules:
- 03-embedded/01-bitops: FIX project/crc32.c: add `#include <inttypes.h>`, the expected-value line is broken (`"0x"CBF43926"`). Use C23 <stdbit.h> where it fits.
- 02-nomalloc, 03-volatile, 05-interrupts, 06-sensor: host-simulated, keep; add tests (project/ must also get the test file; 02 and 03 solutions have main_test.c — turn into the standard test).
- 04-linker: FIX. It targets an ARM Cortex-M layout. Make it work on the host with a host-buildable path: Makefile target `test` builds with host gcc
  `-ffreestanding -nostdlib -static -fno-asynchronous-unwind-tables -T link.ld` (add `/DISCARD/ : { *(.eh_frame*) *(.comment) }` to link.ld) and checks the
  map file / `nm` / `objdump -h` output for section placement (tests/run.sh). Add an optional `arm` target with arm-none-eabi-gcc + `qemu-system-arm -M lm3s6965evb`
  documented as optional (NOT RUN locally). `main` returns int in hosted examples; in the freestanding one use `-ffreestanding` so `void main`/`-Wmain` is no issue, or name the entry `app_main`.
- NEW 03-embedded/07-state-machines: event-driven firmware state machine (table-driven FSM + timer events) for a simulated device, with tests.
- 04-networking-security/01-sockets (use getaddrinfo, IPv4+IPv6), 02-http, 03-serverarch (fork/select/poll/epoll; mention io_uring as further reading): add tests.
- 04-bufferoverflow and 07-hardening: FIX: `gets()` does not exist in C11+. Replace the vulnerable code with an equally vulnerable read that compiles in C23
  (for example `scanf("%s", buf)` or `read(0, buf, 512)` into a 64-byte buffer). Lab compile line: `-fno-stack-protector -no-pie -z execstack -O0`.
  Exploits: python3 scripts, local only, against the lab binary. Keep the educational framing (authorized lab use only, short notice at top of NOTES).
- 05-formatstring, 06-heapexploit: keep, update; tests check the FIXED versions (solution) reject the attack input. solution 05: no unused argc/argv.
- 07-hardening: also cover `-D_FORTIFY_SOURCE=3`, `-fstack-clash-protection`, `-fcf-protection`, `-Wl,-z,relro,-z,now`, checksec-style check via `readelf` in tests/run.sh.
- 08-securefileserver: FIX TOCTOU: is_safe_path() checks the realpath, but handle_client opens a different, unresolved path. Open the sandbox dir once
  (`open(SANDBOX, O_DIRECTORY)`), then `openat(dirfd, rel, O_RDONLY | O_NOFOLLOW)` with `openat2(... RESOLVE_BENEATH)` on Linux as the preferred path and a documented fallback;
  fstat() the opened fd (not stat() on the path). Fix the `-Wcomment` warning (build instructions in a /* */ comment). Tests: request ../../etc/passwd,
  encoded %2e%2e, a symlink pointing outside → 403/404; a normal file → 200 with the right body.
Report file: reports/clang-B.md
