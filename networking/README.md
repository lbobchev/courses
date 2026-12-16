# Networking for Developers: Learn-by-Doing Course

A project-based course on the network protocols that software uses, from IP addresses and sockets to DNS, HTTP, TLS, real-time protocols, reliable clients, troubleshooting, and network security.

The course is for developers who build or run networked software. You write the core of each protocol in Python and test it against the byte examples of the RFCs.

All tests run on `127.0.0.1` or on bytes in memory. No test needs the internet.

Tested with: Python 3.13.5 and Python 3.15.3 (standard library only); OpenSSL 3.5.4; `ss` from iproute2; curl 8.14.

## What you need

- Experience in one programming language. The code is Python.
- Python 3.13 or newer and GNU Make. Module 06 also needs the `openssl` command to make test certificates.
- A Linux or WSL2 environment. The lessons show `ip`, `ss`, `dig`, `curl`, and `nftables` as examples; the tests do not call `dig`, `nft`, or `tcpdump`.

## How each module works

```
module-name/
├── README.md      # Theory, tasks, tests, common mistakes, sources
├── project/       # Starter code with TODO(n) tasks; it builds, its tests fail
└── solution/      # Complete reference code; all tests pass
```

1. Read the `README.md` of the module.
2. Open `project/` and finish the `TODO(n)` tasks one by one.
3. Run `make test` in `project/`. The last result line is `N passed, M failed`.
4. Compare with `solution/` when you are stuck, or to check your work.

Reading modules (the number 00 in some courses) have no `project/` and no `solution/`. You can buy and use each module alone.

## Modules (11 modules)

| Module | Level | Time | What you build |
|--------|-------|------|----------------|
| [Internet Standards: Who Writes Them, How They Fit Together, and How to Read Them](00-history-and-standards/) | Beginner | 2-3 hours (reading module, no code) | A reading module. Who writes internet standards, how the RFCs fit together, and how to read them. |
| [IP Addresses, Subnets and Routing](01-addresses-and-routing/) | Beginner to Intermediate | 4-5 hours | `netcalc.py`, an address calculator for IPv4 and IPv6 with CIDR, subnet splitting, longest-prefix route lookup, and special-purpose blocks. |
| [TCP and UDP Sockets in Python](02-tcp-and-udp-sockets/) | Intermediate | 5-6 hours | `netsock.py`, a socket library with a length-prefixed TCP message protocol and an incremental frame decoder. |
| [DNS: Names, Records and Resolvers](03-dns/) | Intermediate | 5-6 hours | `dnslite.py`, a DNS library with name encoding, compression pointers, queries with EDNS(0), and a response parser. |
| [HTTP Semantics and HTTP/1.1: Methods, Caching, Cookies, and a Safe Parser](04-http-semantics/) | Intermediate | 6-8 hours | The core of an HTTP/1.1 server on raw sockets, with a safe parser, body length rules, chunked encoding, `ETag`, and keep-alive. |
| [HTTP/2, QUIC, and HTTP/3: Frames, Streams, HPACK, and Variable-Length Integers](05-http2-http3-quic/) | Intermediate | 5-7 hours | The binary layer of HTTP/2 (frames, flow control, HPACK) and the variable-length integer of QUIC, tested with RFC byte examples. |
| [TLS 1.3 and PKI: Handshake, Certificates, Mutual TLS, and Post-Quantum Key Exchange](06-tls-and-pki/) | Intermediate | 6-8 hours | A TLS 1.3-only server and client with mutual TLS, certificate checks, and session resumption, with a small test CA. |
| [Real-Time Protocols: WebSocket, Server-Sent Events, Long Polling, gRPC, and WebTransport](07-realtime-protocols/) | Intermediate | 6-8 hours | A WebSocket server core and a Server-Sent Events codec, tested with RFC 6455 byte examples and a raw socket client. |
| [Reliable Network Clients: Timeouts, Retries, and Circuit Breakers](08-reliable-clients/) | Intermediate | 5-7 hours | `ResilientClient`: deadlines, safe retries, full-jitter backoff, `Retry-After`, a retry budget, and a circuit breaker. |
| [Network Troubleshooting: A Method and the Tools](09-troubleshooting/) | Intermediate | 5-7 hours | `netdoctor.py`, a tool that checks a TCP port, an HTTP service, and TLS, and written diagnoses of eight tool outputs. |
| [Network Security: Firewalls, Segmentation, VPNs, and Zero Trust](10-network-security/) | Intermediate | 5-7 hours | `fwrules.py`, a packet filter rule evaluator that finds shadowed rules, with matching `nftables` examples. |

## Course layout

```
networking/
├── 00-history-and-standards/
├── 01-addresses-and-routing/
├── 02-tcp-and-udp-sockets/
├── 03-dns/
├── 04-http-semantics/
├── 05-http2-http3-quic/
├── 06-tls-and-pki/
├── 07-realtime-protocols/
├── 08-reliable-clients/
├── 09-troubleshooting/
├── 10-network-security/
├── README.md      # This catalog
└── STATUS.md      # State, checks not run, open points
```

## Standards and sources

- IETF RFCs, with the status checked in the RFC Editor records on 2026-12-16.
- TLS 1.3: RFC 9846 (July 2026), which obsoletes RFC 8446.
- TCP: RFC 9293. IPv6: RFC 8200. HTTP: RFC 9110, 9111, and 9112 (RFC 9112 is updated by RFC 9931). HTTP/2: RFC 9113. HTTP/3: RFC 9114. QUIC: RFC 9000, 9001, and 9002.
- DNS: RFC 1034 and RFC 1035. WebSocket: RFC 6455. Server identity in certificates: RFC 9525.
- IPv6 documentation prefixes: RFC 3849, updated by RFC 9637.
- NIST SP 800-207 (zero trust architecture), in module 10.
- Python 3.13 and 3.15 documentation for the `socket`, `ssl`, and `unittest` modules.

Each module lists its sources in its own `Sources` section, with the date of the check.

## Course status

`STATUS.md` lists the state of every module, the checks that were not run, and the open points.
