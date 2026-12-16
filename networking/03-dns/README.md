# DNS: Names, Records and Resolvers

> **Level:** Intermediate · **Time:** 5-6 hours · **Tested with:** Python 3.13.5 and Python 3.15.3 (standard library only) on GNU/Linux; `dig` and `resolvectl` for the examples

## What you will build

You build `dnslite.py`, a small DNS library. It has these parts:

- `encode_name` and `decode_name`: the name format, with label limits and compression pointers.
- `build_query`: a query message, with an optional EDNS(0) OPT record.
- `parse_message`: a decoder for a response, with the records A, AAAA, NS, CNAME, PTR, MX, TXT, SOA and SRV.
- `cache_ttl`: the rule for how long a resolver may keep an answer, also for negative answers.
- `StubResolver`: a resolver client with retries, a check of the answer, a fallback to TCP and a cache with a TTL.

The tests start a fake DNS server on `127.0.0.1` (UDP and TCP, port picked by the kernel). They never send a query to a real DNS server.

## What you will learn

- Explain the name tree, zones, delegation, and the roles of stub resolver, recursive resolver and authoritative server.
- Read and write the DNS message format of RFC 1035, including name compression.
- Choose the right record type, and know the rules for `CNAME`.
- Explain how TTL, negative caching and EDNS(0) work.
- Explain DNSSEC and encrypted DNS (DoT, DoH, DoQ) in overview, and say what each one protects.
- Find the cause of common DNS failures with `dig`.

## Before you start

### Skills you need

- You can write Python functions, classes and dataclasses.
- You can use `struct.pack` and `struct.unpack` (a recap is in section 4).
- You know what an IP address and a UDP datagram are.
- You can use a Linux shell.

### Setup

You need Python 3.13 or newer and GNU Make. The tests need no Internet and no root rights.

1. Go to the project folder.

   ```
   cd project
   ```

2. Run the tests. They fail at first.

   ```
   make test
   ```

3. Do the tasks in `dnslite.py`. Each task has a `TODO(n)` mark. The last line of the output has the form `N passed, M failed`.

4. Remove the cache files.

   ```
   make clean
   ```

The finished code is in `solution/`. The tools `dig` and `resolvectl` are for your own experiments. The tests do not use them.

## 1. Names and the name tree

1. The Domain Name System (DNS) maps names to data. The data is mostly IP addresses, but it can be mail servers, text, service locations and keys.
2. A name is a list of labels that you separate with dots. `www.example.com` has three labels. The labels go from the most specific (left) to the least specific (right). The tree has a root, with an empty label. The full name `www.example.com.` ends with a dot for the root.
3. RFC 1035 sets these limits. A label has 1 to 63 octets. A full name has at most 255 octets on the wire. Each label has one length byte, and the name ends with a zero byte.
4. DNS compares names without regard to case. `Example.COM` and `example.com` are the same name. A resolver keeps the case that it got.
5. A domain is a subtree of the name tree. A zone is the part of a domain that one administrator manages. A zone is the unit of delegation. The zone `example.com` can give the zone `sub.example.com` to another team.
6. The top of the tree is the root zone. The top-level domains (TLDs) such as `com`, `org` and `bg` come below it. IANA keeps the root zone data.
7. DNS terms are not always used in the same way. RFC 9499 (March 2024) is the current terminology document. It obsoletes RFC 8499.
8. Some names are reserved. `example.com`, `example.net` and `example.org`, and the TLDs `.test`, `.example`, `.invalid` and `.localhost`, are for documentation and tests (RFC 2606, RFC 6761). Use them in examples.

## 2. Who answers: resolvers and servers

1. A stub resolver is the small client in your program or operating system. It sends one query to a configured recursive resolver and waits for the answer. The Python function `socket.getaddrinfo` uses the system stub resolver.
2. A recursive resolver does the work. It asks other servers, follows the delegations, and keeps the answers in a cache. Your provider, your company and public services run such resolvers.
3. An authoritative server holds the zone data and answers with the final word for its zones. It does not ask other servers.
4. The resolution of `www.example.com` with an empty cache goes like this:
   1. The recursive resolver asks a root server. The root server answers with a referral: the `NS` records of `com` and the addresses of those servers.
   2. The resolver asks a `com` server. It answers with a referral to the servers of `example.com`.
   3. The resolver asks an `example.com` server. It answers with the `A` record, and the `aa` (authoritative answer) flag.
   4. The resolver stores each result and answers the stub.
5. A referral has `NS` records that name the servers. If a server name is inside the zone that it serves, the parent also sends its address in the same answer. This address record is "glue". Without glue, the resolver could not find the server. RFC 9471 gives the current glue rules.
6. A resolver starts with a list of root server addresses (the root hints) and updates it with a priming query. RFC 9609 describes it.
7. A forwarder is a resolver that sends queries to another resolver and does no iteration. Home routers often do this.
8. The operating system also has a local layer. `/etc/hosts`, a local cache (for example `systemd-resolved`) and the search list in `/etc/resolv.conf` come before the network.

## 3. Resource records and types

1. The data of a zone is a set of resource records (RR). Each record has an owner name, a type, a class (almost always `IN`, for Internet), a TTL and type-specific data.
2. Records with the same name and type form a record set (RRset). A resolver caches and signs a whole RRset, not single records.
3. Common types:

| Type | Number | Data | Source |
| --- | --- | --- | --- |
| `A` | 1 | an IPv4 address | RFC 1035 |
| `NS` | 2 | the name of an authoritative server | RFC 1035 |
| `CNAME` | 5 | the canonical name (an alias) | RFC 1035 |
| `SOA` | 6 | zone parameters (see below) | RFC 1035 |
| `PTR` | 12 | a name, for reverse lookups | RFC 1035 |
| `MX` | 15 | a preference number and a mail server name | RFC 1035 |
| `TXT` | 16 | one or more strings | RFC 1035 |
| `AAAA` | 28 | an IPv6 address | RFC 3596 |
| `SRV` | 33 | priority, weight, port and target host | RFC 2782 |
| `CAA` | 257 | which certificate authorities may issue certificates | RFC 8659 |
| `SVCB` | 64 | service binding (alternative endpoints and parameters) | RFC 9460 |
| `HTTPS` | 65 | `SVCB` for HTTP, for example `h3` support and ECH keys | RFC 9460 |

4. An unknown type is not an error. A server or resolver must keep it as opaque data (RFC 3597). This is how new types such as `HTTPS` can be deployed.
5. The `SOA` record has the primary server name, the contact (`hostmaster.example.com` stands for `hostmaster@example.com`), a serial number, the refresh, retry and expire times for secondary servers, and a minimum value. The last field has a new meaning since RFC 2308: it is the time for negative caching (section 7).
6. A `CNAME` says "this name is an alias for another name". The resolver restarts the query with the new name. Rules:
   1. A name with a `CNAME` must have no other record types (apart from DNSSEC types).
   2. So a `CNAME` is not allowed at the zone apex, where `SOA` and `NS` exist.
   3. A chain of aliases works but costs queries. Keep chains short.
7. `MX` and `NS` data must name a host that has an address record. They must not point to a `CNAME`.
8. A `TXT` record has strings of up to 255 octets. Services use `TXT` for domain ownership tokens and for e-mail policies. A long value is split into many strings, and the reader joins them.
9. `SRV` and `HTTPS` records let a client find a port and alternatives without a fixed rule. An `HTTPS` record can tell a browser that the service supports HTTP/3, before the first connection. A client that does not know the type ignores it.
10. A name can have many `A` or `AAAA` records. The server rotates their order. The client must try the next address if the first one fails.

## 4. The message format

1. A DNS message has a 12-byte header and four sections: question, answer, authority and additional. The same format is used for queries and responses (RFC 1035).
2. The header has six 16-bit fields in network byte order.

```
 0  1  2  3  4  5  6  7  8  9 10 11 12 13 14 15
+--------------------------------------------------+
|                       ID                         |
+--+-----------+--+--+--+--+--------+--------------+
|QR|  Opcode   |AA|TC|RD|RA|  Z/AD/CD |   RCODE   |
+--+-----------+--+--+--+--+--------+--------------+
|  QDCOUNT  |  ANCOUNT  |  NSCOUNT  |  ARCOUNT     |
+--------------------------------------------------+
```

3. The ID lets the client match an answer with its query. Use a random value (`secrets.randbelow(65536)`). A predictable ID helps an attacker to forge answers.
4. Flags: `QR` 0 is a query and 1 is a response. `AA` is an authoritative answer. `TC` means that the answer was truncated. `RD` means "recursion desired". `RA` means "recursion available". `AD` and `CD` belong to DNSSEC.
5. The `RCODE` field is the result: 0 `NOERROR`, 1 `FORMERR`, 2 `SERVFAIL`, 3 `NXDOMAIN` (the name does not exist), 4 `NOTIMP`, 5 `REFUSED`.
6. `NOERROR` with no answer records is a special case called "NODATA". The name exists, but it has no record of that type. A client that asks for `AAAA` gets this answer for a name that has only `A`.
7. The question count `QDCOUNT` is one in practice (RFC 9619).
8. A question is a name, a type (2 bytes) and a class (2 bytes). A record is a name, type, class, a 32-bit TTL, a 16-bit data length, and the data.
9. Use `struct` for the fixed fields:

```python
import struct

header = struct.pack("!HHHHHH", 0x1234, 0x0100, 1, 0, 0, 0)
qid, flags, qd, an, ns, ar = struct.unpack_from("!HHHHHH", data, 0)
rd = bool(flags & 0x0100)
rcode = flags & 0x000F
```

10. This is the full query for `example.com` type `A` with ID `0x1234` and the RD flag:

```
12 34 01 00 00 01 00 00 00 00 00 00
07 65 78 61 6d 70 6c 65 03 63 6f 6d 00
00 01 00 01
```

   The first line is the header. The second line is the name: `07 example 03 com 00`. The last line is type 1 (`A`) and class 1 (`IN`).

11. Name compression saves space. A name can end with a pointer: two bytes that start with the bits `11`, and then a 14-bit offset from the start of the message. The pointer says "the rest of this name is at that offset". In a response, the owner name of each answer is usually the pointer `c0 0c`, which points to the question name at offset 12.
12. A decoder must follow pointers with care. A pointer that points to itself, or to a later offset, can make an endless loop. The rule in this module is simple: a pointer must point to an earlier offset than the pointer itself. This always ends. The label type bits `01` and `10` are reserved. Reject them.
13. After the first pointer, the name in the stream ends. The next field starts two bytes after the pointer, not at the end of the name that the pointer references.
14. A decoder must check every length against the size of the data. Parsers that trust the lengths of a message from the network have had many security bugs. In Python, catch `struct.error` and `IndexError`, and raise one clear `ValueError`.

## 5. Transport: UDP, EDNS(0) and TCP

1. DNS uses port 53. A query is usually one UDP datagram. A TCP connection is used when the answer is too big.
2. RFC 1035 limits a UDP message to 512 octets. A bigger answer sets the `TC` flag and sends what fits. The client then repeats the query over TCP. On TCP, each message has a 2-byte length in front of it.
3. TCP support is required for all DNS software (RFC 7766). RFC 9210 describes the operation of DNS over TCP. A firewall that blocks TCP port 53 breaks big answers and zone transfers.
4. Extension Mechanisms for DNS (EDNS(0), RFC 6891) removed the 512-octet limit. The client adds an `OPT` pseudo-record to the additional section. The class field of this record carries the UDP payload size that the client accepts. A value below 512 counts as 512. The TTL field carries the extended flags, for example the `DO` bit ("DNSSEC OK").
5. The query in section 4 with `OPT` has `ARCOUNT` 1 and these extra bytes: `00 00 29 04 d0 00 00 00 00 00 00`. The name is the root (`00`), the type is 41 (`OPT`), the size is `0x04d0` (1232), and the data length is 0.
6. Large UDP answers can be fragmented at the IP layer. Fragments get lost and can be used in attacks. So RFC 9715 recommends a payload size of 1232 bytes. It is based on the IPv6 minimum MTU of 1280. This is the value of the resolver in this module. The 4096 value of older software is not safe in all networks.
7. A server can answer a query of type `ANY` with a small answer (RFC 8482). Do not rely on `ANY`.
8. DNS cookies (RFC 7873, updated by RFC 9018) help a server to find forged source addresses. They use an EDNS option.
9. A resolver must check that an answer matches its query: the ID, the question name and type, the source address and the port. A resolver that does not check can accept forged data. The stub resolver in this module ignores an answer with a wrong ID, and waits for the correct one until the timeout.

## 6. Extended error codes and special cases

1. `SERVFAIL` is a poor message. It can mean a broken zone, a timeout upstream, or a DNSSEC failure. Extended DNS Errors (RFC 8914) add an option with a more exact code and a text. For example, a validating resolver can say "DNSSEC bogus".
2. `REFUSED` means that the server does not want to answer you. It is common when you ask an authoritative server for a name outside its zones, or you ask a closed resolver.
3. Reverse lookups use `PTR` records. The name for `192.0.2.5` is `5.2.0.192.in-addr.arpa`. For IPv6, the name has the 32 nibbles in reverse order below `ip6.arpa`.
4. Multicast DNS (RFC 6762) resolves names in the `.local` domain on one link with no server.

## 7. TTL, caches and negative caching

1. Each record has a Time To Live (TTL). It is a 32-bit number of seconds. A cache may keep the record for that time. After this, it must ask again. RFC 2181 limits the value to 2^31 - 1.
2. A cache returns the remaining TTL, not the original value. A record with TTL 300 that you fetch 100 seconds later has TTL 200.
3. Many caches exist: the recursive resolver, the operating system, the browser and the program. A change in DNS is visible only after all caches that hold the old data have expired.
4. A resolver may cap the TTL. Many have a maximum of one day. The class in this module has `max_ttl`.
5. Plan changes with TTL. Before a planned move of a service, lower the TTL (for example to 300 seconds). Wait for the old TTL to pass. Then change the record. After the move, raise the TTL.
6. Negative answers are cached too (RFC 2308). Two kinds exist: `NXDOMAIN` (the name does not exist) and `NODATA` (the name exists, no record of this type).
7. The time for a negative answer comes from the `SOA` record in the authority section of the answer. It is the smaller of the TTL of that `SOA` record and the `MINIMUM` field of its data. In this module, `cache_ttl` does this.
8. If a negative answer has no `SOA` record, the resolver cannot know a time. The module does not cache it.
9. Failures (`SERVFAIL`, timeout) are not negative answers. RFC 9520 says that a resolver should cache a resolution failure for a short time, and for no more than 5 minutes. This protects servers from retry storms. The resolver in this module does not cache failures.
10. Serve stale (RFC 8767) lets a resolver return an expired record if it cannot reach the authoritative servers. It makes DNS outages less visible.
11. Aggressive use of DNSSEC-validated cache (RFC 8198) lets a validating resolver answer `NXDOMAIN` for many names from cached `NSEC` records.
12. The cache of this module is a dictionary. The key is the lower-case name without the final dot, and the type. A cache in production also has a size limit and a removal rule.

```python
now = clock()
entry = cache.get(key)
if entry is not None and entry.expires_at > now:
    elapsed = int(now - entry.stored_at)
    records = [replace(r, ttl=max(r.ttl - elapsed, 0)) for r in entry.records]
```

13. A clock that you pass as an argument makes tests simple. The tests use a fake clock and "wait" 300 seconds in no time.

## 8. DNSSEC in overview

1. DNS was designed with no security. A forged answer in a cache poisons all users of that cache.
2. DNS Security Extensions (DNSSEC) add digital signatures to the data. The core documents are RFC 4033, RFC 4034 and RFC 4035. RFC 9364 (BCP 237) is the current overview of DNSSEC.
3. The signer adds `RRSIG` records (signatures) to each RRset. The zone publishes its public keys as `DNSKEY` records.
4. The parent zone holds a `DS` record, a hash of the child key. So trust goes down from the root: the root key (the trust anchor) signs the `DS` of `com`, the `com` key signs the `DS` of `example.com`, and so on.
5. A validating resolver checks the chain. A good answer gets the `AD` (authenticated data) flag. A bad answer gets `SERVFAIL`. The stub then often sees only "it does not work".
6. `NSEC` and `NSEC3` records prove that a name does not exist. RFC 9276 gives the parameters that are best for `NSEC3`: no extra iterations.
7. Algorithm advice changes. RFC 9904 (December 2025) defines the process for DNSSEC algorithm recommendations, and it obsoletes RFC 8624. RFC 9905 (December 2025) deprecates SHA-1 based signatures (`RSASHA1` and `RSASHA1-NSEC3-SHA1`). Use ECDSA P-256 or Ed25519 in new zones, and check the current table at IANA.
8. DNSSEC proves that data is authentic. It does not hide the query and the answer. It does not protect the last hop between the stub and the resolver, unless the stub validates.
9. Most mistakes in operation are key rollovers with a wrong `DS`, and expired signatures. Monitor the signature expiry time.

## 9. Encrypted DNS

1. Plain DNS is visible to every device on the path. A third party can read the names that you look up, and can change the answers.
2. Three standards encrypt the path between the stub and the resolver:

| Name | Standard | Transport | Port |
| --- | --- | --- | --- |
| DNS over TLS (DoT) | RFC 7858 | TLS over TCP | TCP 853 |
| DNS over HTTPS (DoH) | RFC 8484 | HTTPS, media type `application/dns-message` | 443 |
| DNS over QUIC (DoQ) | RFC 9250 | QUIC | UDP 853 |

3. RFC 8310 describes the usage profiles of DoT: strict (authenticate the server and fail if you cannot) and opportunistic (encrypt if possible).
4. DoH hides DNS in normal HTTPS traffic. It is easy to deploy in a browser. It also makes it harder for a network operator to apply a DNS policy. The choice of the DoH resolver is a policy question for a company.
5. A client must find the encrypted endpoint of a resolver. RFC 9462 defines "designated resolvers": the client asks the known resolver for `SVCB` records and gets the encrypted names.
6. Encryption protects the link to the resolver. The resolver sees every query. Choose a resolver that you trust.
7. QNAME minimisation (RFC 9156) reduces what the resolver tells to the authoritative servers: the root server only gets `com.` and not the full name. The EDNS Client Subnet option (RFC 7871) does the opposite, and sends part of the client address to the authoritative server. This helps CDNs and costs privacy.
8. A combination is best: DNSSEC for authenticity and DoT, DoH or DoQ for privacy on the last hop. They solve different problems.

## 10. Common failures

| Sign | Likely cause | First step |
| --- | --- | --- |
| `NXDOMAIN` | wrong name, or the record is not yet published | `dig name A` and check the spelling and the zone |
| `NOERROR` with an empty answer | the name exists, but no record of this type | ask for the other type (`AAAA` or `A`) |
| `SERVFAIL` | broken delegation, dead authoritative servers, or a DNSSEC failure | `dig +cd name` (checking disabled) and compare |
| `REFUSED` | you asked a server that does not serve you | use another resolver, or ask the right authoritative server |
| timeout | firewall, wrong resolver address, or UDP loss | try `dig +tcp` and another resolver |
| old address still returned | cache, the old TTL has not expired | `dig @authoritative name` and compare the TTL |
| works with `dig`, fails in the program | the program uses another path: `/etc/hosts`, a search domain, a proxy or its own cache | `getent hosts name` and `resolvectl query name` |
| works for short names only | `search` list and `ndots` in `/etc/resolv.conf` | write the full name with the final dot |
| big answers fail | TCP or fragments are blocked | `dig +tcp`, check the EDNS size |
| `CNAME` at the apex rejected | the rule of section 3 | use an alias feature of your provider, or `A` and `AAAA` records |
| lame delegation | the `NS` records of the parent name a server that does not serve the zone | compare `dig NS zone @parent-server` with the zone |

1. `dig` shows the sections, the flags and the TTL. These commands are the basic ones:

```
dig example.com A
dig +short example.com AAAA
dig @192.0.2.53 example.com MX
dig +trace www.example.com
dig +dnssec example.com A
dig +tcp example.com TXT
dig -x 192.0.2.5
resolvectl query example.com
getent hosts example.com
```

2. `dig +trace` starts at the root and shows each referral. It is the best tool for delegation problems. `getent hosts` uses the same path as most programs.
3. The `ndots` option in the `resolv.conf(5)` file is the minimum number of dots a name needs before the resolver tries it as an absolute name first. A name with fewer dots first goes through the search list. This produces extra queries in containers where `ndots` is 5.
4. A common design error is to put a short TTL on every record "for flexibility". This increases the load, and makes the service depend on DNS for every request. Use short TTLs only where you need fast change.
5. A second error is only one authoritative server. A zone needs at least two servers in different networks.

## Project tasks

1. **`encode_name` (`TODO(1)`)**. Return the wire form. Accept a trailing dot. Return `b"\x00"` for `.` and the empty string. Raise `ValueError` for an empty label, a label above 63 bytes, a non-ASCII label and a name above 255 bytes.
2. **`decode_name` (`TODO(2)`)**. Return `(name, next_offset)`. Follow pointers that point backwards. The name has no final dot, and the root is `"."`. Raise `ValueError` for truncated data, reserved label types, loops and forward pointers.
3. **`build_query` (`TODO(3)`)**. Build the header, the question and the optional `OPT` record. The tests compare exact bytes.
4. **`decode_rdata` (`TODO(4)`)**. Decode `A`, `AAAA`, `NS`, `CNAME`, `PTR`, `MX`, `TXT`, `SOA` and `SRV`. Return the raw bytes for other types. Names in the data can use compression, so you need the whole message.
5. **`parse_message` (`TODO(5)`)**. Decode the header, the questions and the three record sections with `_parse_record`. Raise `ValueError` for every bad or cut message. The tests cut a good message at many places.
6. **`cache_ttl` (`TODO(6)`)**. Return the seconds that a message may stay in the cache, with the rules of section 7.
7. **`StubResolver.resolve` (`TODO(7)`)**. Use the cache, call `_exchange` on a miss, store the result, and reduce the TTL of cached records by the elapsed time.

The transport code is in the starter: `_exchange` has the retry loop, the check of the ID and of the question, and the `TC` fallback. `_exchange_tcp` has the 2-byte length frame.

## Run the tests

```
cd solution
make test
```

Expected last line for `solution/`: `52 passed, 0 failed`.

In `project/` before your work, the last line is `3 passed, 49 failed`. The command exits with a non-zero code while a test fails.

## Common mistakes

- You read a name and use the end of the pointer target as the next offset. The next offset is after the first pointer.
- You allow a pointer to point forward, or to itself. The decoder then loops for ever.
- You decode a name with the length byte `0x40` to `0xBF` as a normal label. These are reserved.
- You forget that `TXT` has many strings, and you read only the first.
- You use `int.from_bytes` or `struct` on data that is shorter than you checked, and you let `struct.error` leave the function.
- You cache `NXDOMAIN` for the TTL of the `SOA` record only, and you forget the `MINIMUM` field.
- You cache a negative answer that has no `SOA`, with a made-up time.
- You do not check the ID and the question of an answer.
- You put a `CNAME` at the zone apex.
- You test DNS code against a real public resolver. The test then depends on the network, and the data changes.

## Going further

1. Add `HTTPS` and `CAA` decoding. Use the formats of RFC 9460 and RFC 8659.
2. Add a size limit and the removal of the oldest entry to the cache.
3. Add serve-stale: return an expired entry if the server does not answer, with TTL 30 (RFC 8767).
4. Write the encoder for a response, and build a small authoritative server on `127.0.0.1` that serves a zone from a dictionary.

## Verification status

- `make test` in `solution/`: `52 passed, 0 failed` (Python 3.13.5). Five repeated runs gave the same line. The tests also pass with Python 3.15.3 in a container (`Ran 52 tests ... OK`).
- `make test` in `project/`: `3 passed, 49 failed` (the stubs fail as intended).
- `diff -r project/tests solution/tests`: no difference.
- `make clean` in both folders removes `__pycache__`. No build output stays.
- NOT RUN: `dig`, `resolvectl` and `getent` commands. The tool `dig` is not on the test machine, and the tests use no external tool.
- Not confirmed: the statement that Kubernetes-style containers often have `ndots` 5 is common knowledge and was not checked in a primary source.

## Sources

- https://www.rfc-editor.org/info/rfc1034 and https://www.rfc-editor.org/info/rfc1035 : DNS concepts and message format, STD 13, label 63 and name 255 limits, 512-octet UDP limit, pointers (checked 2026-12-16).
- https://www.rfc-editor.org/info/rfc9499 : current DNS terminology, obsoletes RFC 8499 (checked 2026-12-16).
- https://www.rfc-editor.org/info/rfc2181 : TTL range up to 2^31 - 1 (checked 2026-12-16).
- https://www.rfc-editor.org/info/rfc2308 : negative caching, SOA TTL and MINIMUM rule (section 5) (checked 2026-12-16).
- https://www.rfc-editor.org/info/rfc9520 : caching of resolution failures, 5 minutes maximum (checked 2026-12-16).
- https://www.rfc-editor.org/info/rfc8767 and https://www.rfc-editor.org/info/rfc8198 : serve stale; aggressive use of the DNSSEC-validated cache (checked 2026-12-16).
- https://www.rfc-editor.org/info/rfc6891 : EDNS(0), OPT record, values below 512 count as 512 (checked 2026-12-16).
- https://www.rfc-editor.org/info/rfc9715 : 1232-byte UDP payload recommendation (checked 2026-12-16).
- https://www.rfc-editor.org/info/rfc7766 and https://www.rfc-editor.org/info/rfc9210 : DNS over TCP, required and operational (checked 2026-12-16).
- https://www.rfc-editor.org/info/rfc9619 : QDCOUNT is usually one (checked 2026-12-16).
- https://www.rfc-editor.org/info/rfc3596 , https://www.rfc-editor.org/info/rfc2782 , https://www.rfc-editor.org/info/rfc8659 , https://www.rfc-editor.org/info/rfc9460 , https://www.rfc-editor.org/info/rfc3597 : AAAA, SRV, CAA, SVCB and HTTPS (types 64 and 65), unknown types (checked 2026-12-16).
- https://www.rfc-editor.org/info/rfc9471 and https://www.rfc-editor.org/info/rfc9609 : glue in referrals; priming queries (RFC 9609 obsoletes RFC 8109) (checked 2026-12-16).
- https://www.rfc-editor.org/info/rfc8482 , https://www.rfc-editor.org/info/rfc7873 , https://www.rfc-editor.org/info/rfc9018 : `ANY` queries, DNS cookies (checked 2026-12-16).
- https://www.rfc-editor.org/info/rfc8914 : extended DNS errors (checked 2026-12-16).
- https://www.rfc-editor.org/info/rfc2606 , https://www.rfc-editor.org/info/rfc6761 , https://www.rfc-editor.org/info/rfc6762 : reserved names, special-use domain names, multicast DNS (checked 2026-12-16).
- https://www.rfc-editor.org/info/rfc4033 , https://www.rfc-editor.org/info/rfc4034 , https://www.rfc-editor.org/info/rfc4035 , https://www.rfc-editor.org/info/rfc9364 , https://www.rfc-editor.org/info/rfc9276 , https://www.rfc-editor.org/info/rfc9904 , https://www.rfc-editor.org/info/rfc9905 : DNSSEC core documents, BCP 237 overview, NSEC3 parameters, algorithm process (obsoletes RFC 8624), SHA-1 deprecation (checked 2026-12-16).
- https://www.rfc-editor.org/info/rfc7858 , https://www.rfc-editor.org/info/rfc8310 , https://www.rfc-editor.org/info/rfc8484 , https://www.rfc-editor.org/info/rfc9250 , https://www.rfc-editor.org/info/rfc9462 : DoT (TCP 853), usage profiles, DoH (`application/dns-message`), DoQ (UDP 853), designated resolvers (checked 2026-12-16).
- https://www.rfc-editor.org/info/rfc9156 and https://www.rfc-editor.org/info/rfc7871 : QNAME minimisation (obsoletes RFC 7816); client subnet (checked 2026-12-16).
- https://www.iana.org/assignments/dns-parameters/dns-parameters.xhtml : the list of record types and RCODEs (page exists; the table of this lesson was checked against the RFCs) (checked 2026-12-16).
- https://man7.org/linux/man-pages/man5/resolv.conf.5.html : `ndots` and the search list (checked 2026-12-16).
- https://docs.python.org/3.13/library/socket.html and https://docs.python.org/3.13/library/struct.html : socket and struct APIs (the struct page was not opened) (checked 2026-12-16).

Content without a source is the author's own design. The module cache rules (no failure caching, the 1232-byte size, `max_ttl` of 86400) are design choices of the project.
