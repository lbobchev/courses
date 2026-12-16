# Networking course status

Target: the protocols of the internet as the RFCs define them today, with Python 3.13 and 3.15. Test command in each folder: `make test`.
Date of this status: 2026-12-16. The main session ran a full sweep on the host: 10 code modules and 1 reading module, 501 checks that passed in the `solution/` folders, and 0 modules with problems.
In each module, the starter builds and its tests fail, as designed. The test folders of `project/` and `solution/` are the same.

## Modules

Done = `README.md`, `project/`, and `solution/` are present, the solution passes all tests, and the starter fails its tests.

| Module | State | solution make test | starter make test | Python 3.15 |
|--------|-------|--------------------|-------------------|-------------|
| 00-history-and-standards | Done (reading) | n/a | n/a | n/a |
| 01-addresses-and-routing | Done | 30 passed, 0 failed | 1 passed, 29 failed (exit 2, expected) | 30 passed, 0 failed |
| 02-tcp-and-udp-sockets | Done | 35 passed, 0 failed | 1 passed, 34 failed (exit 2, expected) | 35 passed, 0 failed |
| 03-dns | Done | 52 passed, 0 failed | 3 passed, 49 failed (exit 2, expected) | 52 passed, 0 failed |
| 04-http-semantics | Done | 86 passed, 0 failed | 8 passed, 78 failed (exit 2, expected) | pass, 86 passed, 0 failed |
| 05-http2-http3-quic | Done | 75 passed, 0 failed | 7 passed, 68 failed (exit 2, expected) | pass, 75 passed, 0 failed |
| 06-tls-and-pki | Done | 19 passed, 0 failed | 3 passed, 16 failed (exit 2, expected) | pass, 19 passed, 0 failed |
| 07-realtime-protocols | Done | 107 passed, 0 failed | 8 passed, 99 failed (exit 2, expected) | pass, 107 passed, 0 failed |
| 08-reliable-clients | Done | 36 passed, 0 failed | 0 passed, 36 failed (exit 2, expected) | pass, 36 passed, 0 failed |
| 09-troubleshooting | Done | 29 passed, 0 failed | 1 passed, 28 failed (exit 2, expected) | pass, 29 passed, 0 failed |
| 10-network-security | Done | 32 passed, 0 failed | 0 passed, 32 failed (exit 2, expected) | pass, 32 passed, 0 failed |

The starter column shows the numbers of the sweep. The exit code 2 of a failing starter is expected. On Python 3.15 the sweep ran the `solution/` folders in Docker with `--network none`. "n/a" means that the sweep did not run that module on Python 3.15.

## Not run

These checks need a tool or an account that the build machine does not have. The modules mark them as NOT RUN.

- Tools that are not installed or not used by the tests:
  - `dig`, `ip`, `ping`, `ss`, and `curl` examples in modules 01 to 03 are samples; the tests do not call them.
  - `nft` (nftables) syntax in module 10 and the WireGuard configuration: not run.
  - `dig`, `tcpdump`, `mtr`, and `traceroute` in module 09: the fixtures are written by hand.
- Real services:
  - Module 05: a real HTTP/2 or HTTP/3 server. Module 06: ACME, ECH, 0-RTT, and an expired-certificate test. Module 07: a real browser, a proxy, and the Autobahn test suite.
- Not implemented:
  - Module 05: HPACK Huffman coding is not implemented (the README says so).
- clang:
  - Module 07 mentions it; it is not installed.

## Not confirmed

The writers could not check these facts on an official page. The module READMEs mark them "not confirmed".

- 06: the exact text of RFC 9846. The RFC Editor record confirms that RFC 9846 obsoletes RFC 8446, 5246, 5077, 6961, 7627, and 8422, but a model summary of the page was the source. A person should check the text.
- 06: the TLS 1.3 cipher suite list and the size of the ML-KEM key share.
- 05: byte details of HPACK and QUIC from memory (the tests pass against the RFC examples) and the removal of the h2c upgrade in RFC 9113.
- 07: RFC 8999, 9218, 8297, 8470, 5789, 8246, 5861, 6585, and 7692.
- 00: the ISO origin of OSI (ISO/IEC 7498-1) and the W3C maturity stages.
- 01: the Ethernet MTU 1500 and dynamic ARP inspection.
- 02 and 03: the meaning of `Recv-Q` and `Send-Q` for listeners in `ss`, `ndots=5` in containers, and the typical Nagle delay.
- 08: the AWS jitter article could not be loaded; the jitter claim is marked not confirmed.
- 10: the nftables wiki page was blocked by a bot check.

## Open points

- All `README.md` files are in the limit of 300 to 450 lines.
- TLS 1.3: RFC 9846 (July 2026) obsoletes RFC 8446. The networking modules name RFC 9846.
- RFC 6265bis is still a draft (revision 22) and Happy Eyeballs v3 has no RFC yet. The modules say so.

Next steps for the owner:

1. Check the RFC 9846 text by hand and the RFC claims that are marked not confirmed.
2. Run the `nft` and WireGuard examples on a host with root access.
3. Run a style pass for Simplified Technical English.
4. Add Huffman coding to the HPACK module if you want the full decoder.

## Tools on the build machine

- Present: gcc 14.2 (supports `-std=c23`), GNU binutils (`as`, `ld`, `objdump`, `readelf`), GNU Make 4.4, Go 1.24.4, Python 3.13.5 (with `sqlite3`, `ssl`, PyYAML 6.0.3), Node.js 24.17 and npm 11.13, bash 5.2, git 2.47, `jq` 1.7, `rg` 14, `curl` 8.14, OpenSSL 3.5.4, `ss`, Docker 29.4. `awk` is mawk 1.3.4.
- Not present: clang, cmake, gdb, valgrind, rustc and cargo, nasm, shellcheck, bats, strace, the `sqlite3` command, `yq`, `tree`, `fd`, `kubectl`, `helm`, `terraform`, `nc`, `dig`, `tshark`.
- Docker images on the machine: `golang:1.27`, `rust:1.100`, `python:3.15-slim`, `node:24-slim`, `node:26-slim`, `gcc:15`, and `python:3.13-slim` (pulled by one writer). The `python:3.15-slim` image has no `make` and no C compiler; the writers ran `python3 tests/run_tests.py` in it.
