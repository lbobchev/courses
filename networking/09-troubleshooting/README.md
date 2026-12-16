# Network Troubleshooting: A Method and the Tools

> **Level:** Intermediate · **Time:** 5-7 hours · **Tested with:** Python 3.13.5 and Python 3.15.3 (standard library only), `openssl` 3.5.4, Linux (`ss` from iproute2 6.15.0, `curl` 8.14.1)

## What you will build

You write `netdoctor.py`, a small tool that checks one target and prints a JSON report. It checks three things: the TCP port is open, the HTTP service answers with a good status, and the TLS version and the days left of the certificate are good. Then you read eight text files with realistic output of `ss`, `curl -v`, `dig`, and `tcpdump`. For each file you write a short diagnosis in `ANSWERS.md`.

The tests run `netdoctor.py` against servers on `127.0.0.1`. They make their own certificates with `openssl`. They also check that your answers name the key facts. All addresses in the text files come from the documentation ranges: RFC 5737 for IPv4 and RFC 3849 and RFC 9637 for IPv6.

## What you will learn

- Use a method that goes up the layers, and find the layer that fails.
- Read `ip addr`, `ip route`, and `ss` output.
- Use `ping`, `traceroute`, `mtr`, `dig`, `curl`, `openssl s_client`, and `tcpdump` for the right question.
- Read a TCP capture: the handshake, the data, the reset, and the retransmissions.
- Know the signature of each common failure: refused, timeout, reset, NXDOMAIN, certificate errors, and an MTU black hole.
- Write a program that classifies a network error and checks a service.

## Before you start

### Prerequisites (skills)

- You can use a Linux shell.
- You know what an IP address, a port, a DNS name, and a TLS certificate are.
- You can write Python functions and use the `socket`, `ssl`, and `http.client` modules at a basic level.

### Setup

1. Install Python 3.13 or newer, `make`, and `openssl`. No Python package is needed.
2. Go to the project folder.

   ```
   cd project
   ```

3. Run the tests. They fail until you finish the tasks.

   ```
   make test
   ```

4. Read `tests/fixtures/q1.txt` to `q8.txt`, and write your answers in `ANSWERS.md`.
5. To run the tool by hand, start any HTTP server on `127.0.0.1` and run:

   ```
   python3 netdoctor.py --port 8000
   ```

Use `netdoctor.py` and the tools in this module only on systems that you own or have the right to test. The tests use `127.0.0.1` only. The tools `dig`, `tcpdump`, `mtr`, and `traceroute` are shown in the lesson. No test needs them.

## 1. A method: work up the layers

1. Do not guess. Take one layer at a time and stop at the first layer that fails. The layers of the TCP/IP model are: link, internet (IP), transport (TCP or UDP), and application (DNS, TLS, HTTP).
2. Start with a clear question. Write down: who talks to whom, which name or address, which port, since when, and what changed. A failure that began after a change has a cause in that change.
3. Check each layer with one command:

| Layer | Question | Tool |
|---|---|---|
| Link | Is the interface up, and does it have an address? | `ip -br addr`, `ip link` |
| Internet | Is there a route? Does the host answer? | `ip route get ADDRESS`, `ping`, `traceroute`, `mtr` |
| Name | Does the name resolve to the right address? | `dig`, `getent hosts NAME` |
| Transport | Is the port open? Who listens? | `ss -tlnp`, `curl -v`, `tcpdump` |
| Security | Is the TLS handshake and the certificate good? | `openssl s_client`, `curl -v` |
| Application | Is the status and the answer good? | `curl -i`, `curl -w`, the service log |

4. Test from both sides. A test on the server itself (`curl http://127.0.0.1:8080/`) removes the network from the problem. A test from the client shows the full path.
5. Change one thing at a time. Write down what you changed. Undo a change that did not help.
6. Compare with a case that works: another client, another server, another port. The difference is the clue.

## 2. Addresses and routes: `ip`

1. `ip -br addr` shows one line for each interface, with its state and its addresses.

```
$ ip -br addr
lo               UNKNOWN        127.0.0.1/8 ::1/128
eth0             UP             192.0.2.50/24 2001:db8:10::50/64 fe80::1c2d:3eff:fe4a:5b6c/64
```

2. A global address, a `fe80::` link-local address, and `127.0.0.1` have different scopes. A link-local address works on one link only.
3. `ip route get ADDRESS` shows the route that the kernel uses for one destination. It shows the next hop, the interface, and the source address.

```
$ ip route get 198.51.100.20
198.51.100.20 via 192.0.2.1 dev eth0 src 192.0.2.50 uid 1000
    cache
```

4. If no route matches, the command fails with `Network is unreachable`. The fix is a route or a default gateway.
5. `ip neigh` shows the ARP (IPv4) and Neighbor Discovery (IPv6) table. A state `FAILED` or `INCOMPLETE` for the gateway means that the host cannot reach the next hop on the link.
6. Use `ping` for a first test. A reply proves that the path works in both directions for ICMP. No reply proves nothing, because many networks drop ICMP. `ping -c 3 -s 1472 -M do ADDRESS` sends a packet that cannot be fragmented. It tests the path MTU (see section 8).

## 3. Sockets: `ss`

1. `ss` shows sockets. It replaces `netstat`. The options that you need are: `-t` (TCP), `-u` (UDP), `-l` (listening), `-n` (numbers, no name lookup), `-p` (process), `-a` (all), and `-o` (timers).
2. The main command is `ss -tlnp`. It lists the TCP ports where a program waits for connections.

```
$ ss -tlnp
State   Recv-Q  Send-Q   Local Address:Port    Peer Address:Port  Process
LISTEN  0       128            0.0.0.0:22           0.0.0.0:*      users:(("sshd",pid=701,fd=3))
LISTEN  0       511          127.0.0.1:8080         0.0.0.0:*      users:(("gunicorn",pid=1840,fd=5))
```

3. Read the column `Local Address`. `127.0.0.1` means loopback only: no other host can connect. `0.0.0.0` means all IPv4 addresses. `[::]` means all IPv6 addresses (and often IPv4 too). A specific address means one interface.
4. For a listening socket, `Recv-Q` is the number of connections that wait in the accept queue, and `Send-Q` is the size of the queue (the backlog). A `Recv-Q` near `Send-Q` means that the program is too slow to accept.
5. If the program is not in the list, no program listens. The service is down or it listens on a different port.
6. `ss -tan` shows all TCP connections with their state. Count the states:

```
$ ss -tan | awk 'NR>1 {c[$1]++} END {for (s in c) print c[s], s}'
```

7. The TCP states that you must know come from RFC 9293 section 3.3.2:
   - `SYN-SENT`: a client sent a SYN and waits. Many sockets in this state show a peer that does not answer.
   - `ESTAB`: the connection is open.
   - `TIME-WAIT`: the side that closed first waits some time at the end. Many `TIME-WAIT` sockets are normal for a busy client.
   - `CLOSE-WAIT`: the peer closed its side, and the local program did not call `close` yet. Many sockets in this state show a program that does not close its sockets.
8. `ss -tni` adds TCP details for each connection: the round-trip time, the congestion window, and the number of retransmissions.

## 4. Names: `dig`

1. `dig NAME` asks the resolver of the host and shows the full answer. `dig +short NAME` shows only the data. `dig NAME @192.0.2.53` asks one specific server. `dig +trace NAME` follows the delegation from the root.
2. Read the `status` in the header:
   - `NOERROR` with an answer: the name exists and has data.
   - `NOERROR` with an empty answer (NODATA): the name exists, but not with this record type. For example, a name with an `A` record and no `AAAA` record.
   - `NXDOMAIN`: the name does not exist. RFC 8020 says that if a name does not exist, no name below it exists either.
   - `SERVFAIL`: the resolver failed, for example because of a broken DNSSEC signature or an unreachable server.
   - `REFUSED`: the server does not want to answer you.
3. The authority section of a negative answer carries the SOA record. Its last field is the time to cache the negative answer (RFC 2308).
4. `getent hosts NAME` uses the same path as most programs (`/etc/nsswitch.conf`, `/etc/hosts`, and the resolver). `dig` goes to DNS only. If `dig` works and your program fails, check `/etc/hosts`, the search domains in `/etc/resolv.conf`, and the cache of the local resolver.
5. A program that uses an old cached address after a change shows a TTL problem. Compare the TTL in the answer with the time since the change.

## 5. HTTP and TLS: `curl` and `openssl`

1. `curl -v URL` shows the connection steps. Lines that start with `*` are the connection details. Lines with `>` are the request, and lines with `<` are the response.
2. A good order of lines is: `Trying`, `Connected`, the TLS handshake lines, the request, and the response. The last line that you see is the step that failed.
3. `curl -sS -o /dev/null -w` prints the timing of each phase. The variables `time_namelookup`, `time_connect`, `time_appconnect`, `time_starttransfer`, and `time_total` count from the start. The difference between two values is the time of one phase.

```
$ curl -sS -o /dev/null -w 'dns %{time_namelookup} tcp %{time_connect} tls %{time_appconnect} first-byte %{time_starttransfer} total %{time_total} code %{http_code}\n' https://www.example.org/
dns 0.012 tcp 0.031 tls 0.075 first-byte 0.190 total 0.201 code 200
```

4. In this example, DNS took 12 ms, the TCP handshake took 19 ms, TLS took 44 ms, and the server needed 115 ms to start the answer. A big gap in one phase shows where to look.
5. The exit codes of `curl` are part of the signature (they come from libcurl):

| Exit code | Name | Usual cause |
|---|---|---|
| 6 | `CURLE_COULDNT_RESOLVE_HOST` | The name does not resolve |
| 7 | `CURLE_COULDNT_CONNECT` | Refused, or no route |
| 28 | `CURLE_OPERATION_TIMEDOUT` | A timeout: no answer in time |
| 35 | `CURLE_SSL_CONNECT_ERROR` | The TLS handshake failed |
| 56 | `CURLE_RECV_ERROR` | A reset while it received data |
| 60 | `CURLE_PEER_FAILED_VERIFICATION` | The certificate is not trusted |

6. `openssl s_client -connect HOST:443 -servername HOST` makes a TLS connection and prints the certificate chain, the protocol version, and the verify result. The `-servername` option sends the SNI (the host name that the client wants). Without SNI, a server with many sites can send the wrong certificate.
7. Show the dates and the names of a certificate:

```
$ echo | openssl s_client -connect HOST:443 -servername HOST 2>/dev/null | openssl x509 -noout -dates -subject -ext subjectAltName
```

8. A client checks the host name against the Subject Alternative Name (SAN) list, not against the common name. RFC 9525 describes this check. A certificate also has a validity time (`notBefore` and `notAfter`, RFC 5280).
9. Many ACME certificates are valid for a short time. A missed renewal shows as an expired certificate on one morning. Monitor the days left. `netdoctor.py` does this.
10. TLS 1.3 is specified in RFC 9846 (July 2026). It obsoletes RFC 8446. The old versions TLS 1.0 and 1.1 are deprecated (RFC 8996). If a client and a server have no common version or cipher, the handshake fails with an alert.

## 6. Packets: `tcpdump`

1. `tcpdump` shows packets. It needs root rights (or the capability to capture). Use it when the logs and the other tools do not explain the problem. Capture on the correct interface and filter early.
2. Common options: `-i eth0` (the interface, or `any`), `-nn` (no name or port lookup), `-c 20` (stop after 20 packets), `-w file.pcap` (write a file for later), `-r file.pcap` (read a file), `-s 0` (full packets; this is the default now), and `-X` (show the data).
3. A filter is a Berkeley Packet Filter (BPF) expression. Put it at the end:

```
sudo tcpdump -nn -i eth0 host 203.0.113.80 and tcp port 8443
sudo tcpdump -nn -i any udp port 53
sudo tcpdump -nn -i eth0 'tcp[tcpflags] & (tcp-syn|tcp-rst) != 0'
sudo tcpdump -nn -i eth0 icmp or icmp6
```

4. The first filter shows one conversation. The second shows DNS. The third shows only the packets with a SYN or a RST flag. The fourth shows ICMP, where the "fragmentation needed" messages are.
5. A line has the form `time IP src.port > dst.port: Flags [..], seq .., ack .., win .., options [..], length N`. The flags are letters:

| Flag | Meaning |
|---|---|
| `S` | SYN: starts a connection |
| `S.` | SYN-ACK: the answer to a SYN |
| `.` | ACK only |
| `P.` | PSH and ACK: data |
| `F.` | FIN and ACK: a normal close |
| `R` or `R.` | RST: the connection is reset |

6. A healthy start has three lines: `[S]`, then `[S.]`, then `[.]`. Time stamps tell the round-trip time: the gap between the `[S]` and the `[S.]`.
7. Read in this order:
   1. Does the SYN go out? If not, the problem is on the client (a route or a local rule).
   2. Does a SYN-ACK come back? If not, the SYN is lost, filtered, or the server is down.
   3. Does a RST come back instead? The port is closed (a refused connection).
   4. After the handshake, do the data go out and does an ACK come back? An ACK proves that the peer got the data.
   5. Who sends the first `F` or `R`? That side ended the connection.
8. A retransmission has the same `seq` as an earlier packet. The delay between retransmissions grows, usually doubling (RFC 6298 describes the retransmission timer). Many retransmissions show a lost packet or a dead peer.
9. A capture file can hold secrets. Keep it private and delete it when you finish.

## 7. The path: `traceroute` and `mtr`

1. `traceroute HOST` sends packets with a growing hop limit (TTL in IPv4). Each router that drops a packet sends back an ICMP "time exceeded" message. This shows the routers on the path.
2. `mtr HOST` does the same again and again and shows the loss and the delay of each hop. Use `mtr -rwzc 50 HOST` for a report.
3. A hop that shows `* * *` does not always mean a problem. Many routers do not answer these probes, but they still forward the traffic. The loss that matters is the loss that continues to the last hop.
4. A delay that grows at one hop and stays high to the end shows a slow link there. A high delay at one hop only, with a normal delay after it, shows a router that is slow to answer probes. It is not a problem for the traffic.
5. A path can differ for each protocol and each direction. A `traceroute` shows the forward path only.

## 8. Failure signatures

Learn these patterns. They are the core of the module.

### Connection refused

1. The client sends a SYN and gets a RST at once. `curl` exit code 7, Python `ConnectionRefusedError`, errno 111.
2. No program listens on that address and port, or the program listens on another address. Check `ss -tlnp` on the server.
3. A firewall rule with a "reject" action gives the same signature. Check the rules.
4. A refusal is fast. A timeout is slow. This difference is the first clue.

### Timeout

1. The client sends a SYN, and nothing comes back. The kernel retransmits the SYN with growing delays. `curl` exit code 28, Python `TimeoutError`.
2. Causes: a firewall or a security group that drops the packets, a wrong route, a dead host, or a full network link.
3. A capture on the client shows only SYN packets. A capture on the server shows whether the SYN arrives. If it arrives and the server answers, the loss is on the way back.

### Connection reset

1. A packet with the RST flag ends the connection in the middle of the exchange. `curl` exit code 56, Python `ConnectionResetError`, errno 104.
2. Causes: the application crashed or closed the socket with unread data, a proxy or a load balancer closed the connection (an idle limit, a size limit), a firewall removed the state of the connection, or a server that expects TLS gets plain text.
3. The time of the RST is the clue. A reset after exactly 60 seconds shows an idle limit. A reset right after the request shows a rejection by the application or a proxy.

### NXDOMAIN and resolution errors

1. `curl` exit code 6, Python `socket.gaierror`. `dig` shows `NXDOMAIN` for a name that does not exist.
2. Check for a typo, the search domain, a record that is missing in the zone, a zone that is not delegated, or a split-horizon DNS (the name exists inside the company network only).
3. `SERVFAIL` shows a problem in the resolver or in the zone (see section 4).

### Certificate errors

1. `curl` exit code 60 and Python `ssl.SSLCertVerificationError`. The message tells the reason:
   - `certificate has expired`: the date is after `notAfter`. Renew the certificate. Check the clock of the client as well.
   - `no alternative certificate subject name matches target host name`: the SAN list does not have the name. A wrong certificate on the server, a missing SNI, or a request to an IP address.
   - `unable to get local issuer certificate`: the chain is not complete, or the issuer is not in the trust store. The server must send the intermediate certificates.
   - `self-signed certificate`: there is no trusted issuer. Add the CA to the trust store of the client. Do not turn off the check.
2. Never use `curl -k` or `verify=False` as a fix. It removes the protection and hides the real problem.

### MTU black hole

1. The symptoms: small requests work, large transfers hang. The TCP handshake works. The TLS handshake can hang at the Server Hello, because that message is large.
2. The cause: a link on the path has a smaller MTU (the largest packet size) than the hosts expect, and the ICMP message that reports this is filtered. For IPv4, the router sends "fragmentation needed" (ICMP type 3, code 4, RFC 1191). For IPv6, the router sends "Packet Too Big" (RFC 4443), and RFC 8201 describes the discovery. A firewall that drops all ICMP breaks this.
3. A capture on the client shows full-size segments that the server sends again and again, and the client never gets them. See `tests/fixtures/q7.txt`.
4. A test: `ping -M do -s 1372 ADDRESS` (a 1400 byte packet, with the "do not fragment" flag). Reduce the size until it works.
5. Fixes: allow the needed ICMP messages, lower the MTU or the MSS (the TCP maximum segment size) on the tunnel, or use a method that does not depend on ICMP. Packetization Layer Path MTU Discovery (RFC 4821, updated by RFC 8899) probes the size with the data packets themselves.

### Sockets that stay in CLOSE-WAIT

1. The peer closed the connection, and the local program does not close its side. The sockets and the file descriptors grow in number until the limit. Then `accept` fails with `Too many open files`.
2. The fix is in the code: close the socket in all paths, also in the error paths. Use `with` in Python.

## 9. A short field guide

| Symptom | First command |
|---|---|
| "Connection refused" | `ss -tlnp` on the server |
| It hangs, then times out | `tcpdump` on both sides for the SYN |
| Works on the server, not from outside | `ss -tlnp` (the bind address), then the firewall |
| "Could not resolve host" | `dig NAME`, `getent hosts NAME` |
| Certificate error | `openssl s_client`, `date -u` |
| Small works, large hangs | `ping -M do -s SIZE` |
| Slow, but it works | `curl -w` timings, then `ss -ti` |
| Works for some users only | Compare the path, the DNS answer, and the client version |

## Project tasks

The tool is in `project/netdoctor.py`. The answers are in `project/ANSWERS.md`. Each task has a `TODO(n)`.

1. `classify_error(exc)`: map an exception to `"certificate"`, `"tls"`, `"refused"`, `"reset"`, `"timeout"`, `"dns"`, or `"other"`. The subclass `ssl.SSLCertVerificationError` must come before `ssl.SSLError`.
2. `check_port(host, port, timeout)`: open a TCP connection. Return a result with state `"open"` or the state from `classify_error`.
3. `check_http(host, port, path, timeout)`: send a `GET`. A status from 200 to 399 is good. Return the status in the result.
4. `days_left(not_after, now)`: return the whole days to the expiry date. Use `ssl.cert_time_to_seconds`. Round down.
5. `check_tls(host, port, cafile, timeout, warn_days, now)`: connect with a default context that uses `cafile`. Return the protocol version and the days left. Fewer days than `warn_days` gives state `"expiring"`.
6. `build_report(target, checks)`: return the dictionary with `target`, `ok` (all checks good), and `checks`.
7. `ANSWERS.md`: answer the eight questions. Name the evidence and the next step. The tests look for key facts in each answer. Write at least 15 words for each answer.

## Run the tests

```
cd solution
make test
```

The last line for `solution/` is `29 passed, 0 failed`. In `project/`, the first run shows `1 passed, 28 failed`. The passed test checks that the fixtures use documentation addresses only.

The TLS tests start a TLS 1.3 server on `127.0.0.1` with a certificate that `openssl` makes in a temporary folder. The tests check: a good certificate, a certificate from an unknown CA, a certificate with 3 days left, a port with no TLS, and a closed port.

## Common mistakes

- **Reading the first error only.** `curl` can show many lines. The last line before the exit shows the failed step.
- **Testing from one side only.** A service can work on the server and fail from the client.
- **Trusting `ping` too much.** ICMP is often filtered. A failed `ping` does not mean that the host is down. A good `ping` does not mean that the port is open.
- **Catching `OSError` and printing the same message.** `ConnectionRefusedError`, `TimeoutError`, and `ssl.SSLCertVerificationError` need different fixes. Classify them.
- **Turning off certificate checks to "fix" an error.** Fix the certificate or the trust store.
- **Using the real addresses of your network in a question for help.** Use documentation addresses and remove secrets from captures.
- **Capturing with no filter.** The file is large and hard to read. Filter by host and port.

## Going further

1. Add a DNS check to `netdoctor.py`: resolve a name with `socket.getaddrinfo` and report the addresses and the time.
2. Add the timing of each phase (connect, TLS, first byte) to the HTTP check, and report a warning when one phase is slow.
3. Write a parser for the `tcpdump -nn` text lines. Report the handshake time, the number of retransmissions, and who sent the first RST.
4. Capture your own traffic to `127.0.0.1` with `sudo tcpdump -i lo -nn port 8000` while you run `netdoctor.py`. Find the handshake and the close in the capture.

## Verification status

- `make test` in `solution/` with Python 3.13.5: `29 passed, 0 failed`.
- `make test` in `solution/` with Python 3.15.3 (Docker image `python:3.15-slim`, `--network none`): `29 passed, 0 failed`.
- `make test` in `project/` with Python 3.13.5: `1 passed, 28 failed` (the exit code is not 0).
- `diff -r project/tests solution/tests`: no difference.
- The fixture files are written by the author. They follow the output format of the tools, but they are not captures of a real system.
- NOT RUN: `dig`, `tcpdump`, `mtr`, and `traceroute` are not installed on the test machine, so the examples that use them were not run.
- NOT RUN: a real MTU black hole test needs a path with a small MTU.

## Sources

- https://www.rfc-editor.org/rfc/rfc9293.html - TCP, the connection states (`SYN-SENT`, `ESTABLISHED`, `TIME-WAIT`, `CLOSE-WAIT`) and the RST segment; Internet Standard, not obsoleted (checked 2026-12-16).
- https://www.rfc-editor.org/rfc/rfc6298.html - the retransmission timer (the fact that the delay grows is the author's summary; the RFC was not re-read in detail).
- https://www.rfc-editor.org/rfc/rfc2308.html - negative caching and the SOA minimum field; RFC 2308 is updated by RFC 8020 and others, not obsoleted (checked 2026-12-16).
- https://www.rfc-editor.org/rfc/rfc8020.html - NXDOMAIN means that nothing exists below the name; Proposed Standard (checked 2026-12-16).
- https://www.rfc-editor.org/rfc/rfc9846.html - TLS 1.3, July 2026, obsoletes RFC 8446 (found through the RFC Editor index data for RFC 8446, "obsoleted by RFC 9846") (checked 2026-12-16).
- https://www.rfc-editor.org/rfc/rfc9525.html - service identity in TLS, Proposed Standard, November 2023; it obsoletes RFC 6125 (checked 2026-12-16).
- https://www.rfc-editor.org/rfc/rfc5280.html - certificate validity period `notBefore` and `notAfter` (checked 2026-12-16 for the RFC status only).
- https://www.rfc-editor.org/rfc/rfc1191.html - IPv4 Path MTU Discovery and the ICMP "fragmentation needed" message (checked 2026-12-16 for the RFC status only).
- https://www.rfc-editor.org/rfc/rfc8201.html - Path MTU Discovery for IPv6, Internet Standard (checked 2026-12-16).
- https://www.rfc-editor.org/rfc/rfc4443.html - ICMPv6 and the Packet Too Big message (checked 2026-12-16 for the RFC status only).
- https://www.rfc-editor.org/rfc/rfc4821.html and https://www.rfc-editor.org/rfc/rfc8899.html - Packetization Layer Path MTU Discovery; RFC 8899 updates RFC 4821 (checked 2026-12-16).
- https://www.rfc-editor.org/rfc/rfc5737.html, https://www.rfc-editor.org/rfc/rfc3849.html, and https://www.rfc-editor.org/rfc/rfc9637.html - the documentation address blocks for IPv4 and IPv6; RFC 9637 adds a larger IPv6 documentation prefix (checked 2026-12-16).
- https://curl.se/libcurl/c/libcurl-errors.html - the exit codes 6, 7, 28, 35, 56, and 60 (checked 2026-12-16).
- `curl --manual` of curl 8.14.1 on the test machine - the `--write-out` variables `time_namelookup`, `time_connect`, `time_appconnect`, `time_starttransfer`, `time_total`, and `http_code` (checked 2026-12-16).
- https://www.tcpdump.org/manpages/tcpdump.1.html - the line format and the TCP flag letters `S`, `F`, `P`, `R`, and `.` (checked 2026-12-16).
- https://man7.org/linux/man-pages/man8/ss.8.html, https://man7.org/linux/man-pages/man8/ip-route.8.html, and https://www.openssl.org/docs/man3.5/man1/openssl-s_client.html - the pages exist (HTTP 200). The options in this lesson come from the author's experience and from `ss -h` on the test machine; the pages were not read in full.
- https://www.rfc-editor.org/rfc/rfc8996.html - TLS 1.0 and 1.1 are deprecated; Best Current Practice, March 2021 (checked 2026-12-16).

Content without a source is the author's own design.
