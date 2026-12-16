# Course spec: computer networking for software developers (NEW folder `networking/`)

Read `WAVE-2026-12.md` first, then `STANDARD.md` and `README-WRITER.md`.

Audience: general software developers who know one programming language. Each module is sold alone.
Target: GNU/Linux. Code: Python standard library only (runs on Python 3.13 and 3.15). Tools in examples: `ss`, `ip`, `curl`, `openssl`.
`dig`, `nc`, `tcpdump`, `tshark`, `traceroute`, `mtr` are NOT present: show them in the lesson, never in a test.
The base of the course is the current IETF standards. Name the RFC number for each protocol fact and check that no newer RFC
made it obsolete (the RFC Editor page shows "Obsoleted by"). Tests: `make test` -> `python3 -m unittest`, offline, `127.0.0.1`, port 0.

Modules (folder names exact):

00-history-and-standards: reading module, no code. How Internet standards are made (IETF, RFC streams, IANA, W3C, WHATWG, IEEE 802);
   the OSI model and the TCP/IP model; a timeline from ARPANET to HTTP/3; a table of the CURRENT core RFCs (IP, IPv6 RFC 8200,
   TCP RFC 9293, UDP, DNS, TLS 1.3 RFC 8446, HTTP RFC 9110-9114, QUIC RFC 9000-9002) with what each one replaced; how to read an RFC.
01-addresses-and-routing: IPv4 and IPv6 addresses, CIDR (RFC 4632), private and special ranges (the IANA special-purpose registries),
   subnets, MTU and fragmentation, ARP and Neighbor Discovery, the routing table and longest-prefix match, NAT, `ip addr` / `ip route`.
   Project: `netcalc.py` - parse CIDR, network / broadcast / host range, contains, split into subnets, longest-prefix route lookup.
   The learner may NOT use the `ipaddress` module in the solution functions; the tests compare the results with `ipaddress`.
02-tcp-and-udp-sockets: TCP (RFC 9293): handshake, byte stream, flow control, close and half-close, RST, `SO_REUSEADDR`, backlog,
   Nagle and `TCP_NODELAY`, keepalive; UDP (RFC 768): datagrams, loss, order; message framing; blocking, timeouts, `selectors`.
   Project: a length-prefixed message protocol (`send_msg` / `recv_msg` that handle partial reads), an echo server for many clients with
   `selectors`, and a UDP request client with timeout and retry.
03-dns: names, zones, resolvers and authoritative servers, record types (A, AAAA, CNAME, MX, TXT, NS, SOA, SRV, CAA, HTTPS/SVCB
   RFC 9460), the message format (RFC 1035), TTL and caches, negative caching (RFC 2308), EDNS(0) (RFC 6891), DNSSEC in overview,
   encrypted DNS (DoT RFC 7858, DoH RFC 8484, DoQ RFC 9250), common failures.
   Project: encode a query and decode a response (with name compression), plus a stub resolver with a TTL cache. The tests start a fake
   UDP DNS server on 127.0.0.1.
04-http-semantics: HTTP semantics (RFC 9110), caching (RFC 9111), HTTP/1.1 messages (RFC 9112): methods, safe and idempotent methods,
   status codes, headers, content negotiation, conditional requests (`ETag`, `If-None-Match`), ranges, persistent connections, chunked
   coding, cookies (RFC 6265 and the state of its revision), request smuggling as a parser problem.
   Project: a small HTTP/1.1 server on raw sockets: request parser with size limits, keep-alive, chunked responses, `ETag` and 304.
05-http2-http3-quic: why HTTP/2 (RFC 9113): binary frames, streams, multiplexing, HPACK (RFC 7541), flow control, the removal of
   server push in browsers; why QUIC (RFC 9000, 9001, 9002) and HTTP/3 (RFC 9114): UDP, streams with no head-of-line blocking,
   connection migration, 0-RTT and its replay risk, QPACK (RFC 9204), discovery with `Alt-Svc` and HTTPS records; adoption today.
   Project: an HTTP/2 frame codec (frame header, DATA, HEADERS, SETTINGS, WINDOW_UPDATE) and HPACK integer and static-table decoding.
   No network in this project.
06-tls-and-pki: TLS 1.3 (RFC 8446): handshake, key schedule in overview, cipher suites, SNI, ALPN, session resumption, 0-RTT;
   certificates (RFC 5280), chains, trust stores, revocation (the state of OCSP and CRLs today), ACME (RFC 8555), certificate lifetimes
   (the CA/Browser Forum ballot SC-081 schedule), mutual TLS, Encrypted Client Hello, post-quantum key exchange (ML-KEM, FIPS 203, the
   hybrid group X25519MLKEM768); the deprecation of TLS 1.0 and 1.1 (RFC 8996).
   Project: `make certs` builds a local CA, a server certificate and a client certificate with `openssl`. The learner writes a TLS 1.3-only
   server and client with the `ssl` module, with mutual TLS. Tests: wrong CA fails, no client certificate fails, TLS 1.2 fails.
07-realtime-protocols: WebSocket (RFC 6455): the upgrade handshake, frames, masking, ping/pong, close codes; Server-Sent Events
   (the WHATWG HTML standard); long polling; gRPC over HTTP/2 in overview; WebTransport in overview (state its standard status).
   Project: the WebSocket accept-key computation, a frame encoder/decoder with masking and fragmentation, and an echo server. The tests
   use a raw-socket client.
08-reliable-clients: timeouts (connect, read, total), retries with exponential backoff and jitter, retry budgets, idempotency,
   connection pools, DNS and load balancing (L4 and L7), Happy Eyeballs (RFC 8305 and its revision), congestion control in overview
   (CUBIC RFC 9438, BBR), circuit breaker, the `Retry-After` header (RFC 9110) and rate-limit headers (state the draft status).
   Project: a resilient HTTP client wrapper: deadline, backoff with full jitter (injected random source and clock), retry only for safe
   cases, `Retry-After`, circuit breaker. The tests use a scripted flaky server on 127.0.0.1.
09-troubleshooting: a method (work up the layers), `ip`, `ss -tlnp`, `ping`, `traceroute` / `mtr`, `dig`, `curl -v` and `curl -w`,
   `openssl s_client`, `tcpdump` filters and how to read a capture, common failure signatures (refused, timeout, reset, NXDOMAIN,
   certificate errors, MTU black hole).
   Project: (a) `netdoctor.py`: checks for a target on 127.0.0.1 (port open, HTTP status, TLS version and certificate days left) with
   a JSON report; (b) 8 diagnosis questions on fixture outputs (text files with `ss`, `curl -v`, and `tcpdump` output); answers go in
   `ANSWERS.md` and the tests check keywords.
10-network-security: packet filters and stateful firewalls (`nftables`), default deny, network segmentation, NAT is not a firewall,
   VPNs (WireGuard, IPsec), zero trust architecture (NIST SP 800-207), service identity and mutual TLS (SPIFFE), DDoS classes and
   source address validation (BCP 38), DNS and BGP risks (RPKI in overview).
   Project: a firewall rule evaluator: parse a small rule file (ordered allow/deny rules with CIDR, port ranges, protocol, default
   policy), decide for a packet, and report shadowed rules. Tests only; no real firewall change.

Split: agent `net-a` = 00 to 03; agent `net-b` = 04 to 07; agent `net-c` = 08 to 10.
