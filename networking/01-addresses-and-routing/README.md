# IP Addresses, Subnets and Routing

> **Level:** Beginner to Intermediate · **Time:** 4-5 hours · **Tested with:** Python 3.13.5 and Python 3.15.3 (standard library only) on GNU/Linux; `ip` from iproute2 for the examples

## What you will build

You build `netcalc.py`, a small address calculator. It parses IPv4 and IPv6 addresses and CIDR networks (CIDR is Classless Inter-Domain Routing, the prefix notation such as `10.0.0.0/8`). It computes the netmask, the last address and the host range of a network. It tests if an address is in a network and splits a network into subnets. It finds the best route in a routing table with the longest-prefix match rule. It names the special-purpose block of an address, for example `private` or `loopback`.

You may not use the `ipaddress` module in your solution. The tests use it as the reference answer.

## What you will learn

- Explain how an IPv4 address and an IPv6 address are built, and write both in the standard text form.
- Calculate the network, the broadcast address, the host range and the subnets of a CIDR block.
- Name the private and special-purpose ranges and find them in the IANA registries.
- Explain MTU, fragmentation and path MTU discovery, and why a filtered ICMP message breaks connections.
- Explain how ARP and IPv6 Neighbor Discovery find a link-layer address.
- Choose a route with the longest-prefix match rule and read `ip route` output.
- Explain what NAT does and why NAT is not a security boundary.

## Before you start

### Skills you need

- You can write Python functions, loops and classes.
- You know what binary numbers and bit operations (`&`, `|`, `<<`, `>>`) are. Section 3 gives a short recap.
- You can use a Linux shell.

### Setup

You need Python 3.13 or newer, GNU Make and a Linux shell. The tests need no network and no root rights. They use only the standard library.

1. Go to the project folder.

   ```
   cd project
   ```

2. Run the tests. Every test fails at first, because the functions are stubs.

   ```
   make test
   ```

3. Do the tasks in `netcalc.py`. Each task has a `TODO(n)` mark. The last line of the test output has the form `N passed, M failed`.

4. When all tests pass, try the program.

   ```
   python3 netcalc.py 192.168.1.77/26
   ```

5. Remove the cache files.

   ```
   make clean
   ```

The finished code is in `solution/`.

## 1. What an IP address does

1. The Internet Protocol (IP) moves a packet from one host to another host. It is "best effort": a packet can be lost, repeated, delayed or reordered. Higher protocols such as TCP add the reliability.
2. An IP address names a network interface, not a computer. A host with two interfaces has two addresses (or more).
3. Two versions are in use. IPv4 uses 32-bit addresses (RFC 791). IPv6 uses 128-bit addresses (RFC 8200, which replaced RFC 2460).
4. Each address has two parts: a network prefix and a host part. Hosts with the same prefix are on the same link and reach each other directly. All other traffic goes to a router.
5. The prefix length says how many leading bits form the network part. You write it after a slash: `192.168.1.0/24`.

## 2. IPv4 addresses and CIDR

1. An IPv4 address has 32 bits. You write it as four decimal numbers (octets) that you separate with dots: `192.168.1.77`. Each octet is 0 to 255.
2. The first design split the address space into fixed classes (A, B, C). This wasted addresses and made routing tables big. In 1993 the IETF introduced Classless Inter-Domain Routing (CIDR), so that a network prefix can have any length from 0 to 32.
3. RFC 4632 is the current CIDR document. It obsoletes RFC 1519. It says that forwarding is done on a longest-match basis.
4. A network of prefix length `p` has `2^(32-p)` addresses. A `/24` has 256 addresses. A `/16` has 65536. A `/32` is one single host.
5. In a normal IPv4 subnet, two addresses are not for hosts. The first address (all host bits 0) names the network. The last address (all host bits 1) is the directed broadcast address.
6. Two exceptions exist. A `/31` has two addresses and both are hosts, for point-to-point links (RFC 3021). A `/32` has one address.
7. The text form is strict. A parser must reject `256.1.1.1`, `1.2.3`, and octets with leading zeros such as `01.2.3.4`. A leading zero can mean "octal" in old software, so different programs read the same text as different addresses.

## 3. Masks and prefixes with bit operations

1. A netmask has `p` one-bits and then zero-bits. For `/24` it is `255.255.255.0`.
2. You treat an address as one integer. Then every question about a prefix is a bit operation.

```python
def v4_to_int(text):
    a, b, c, d = (int(x) for x in text.split("."))
    return (a << 24) | (b << 16) | (c << 8) | d

prefix = 26
host_bits = 32 - prefix
mask = ((1 << 32) - 1) ^ ((1 << host_bits) - 1)
addr = v4_to_int("192.168.1.77")

network = addr & mask
last = network | ((1 << host_bits) - 1)
in_network = (addr >> host_bits) == (network >> host_bits)
```

3. `addr & mask` clears the host bits and gives the network address. `network | host_mask` sets all host bits and gives the last address.
4. To test membership, compare the top `p` bits. The shift `>> host_bits` removes the host bits, so only the prefix stays.
5. `192.168.1.77/26` is in the network `192.168.1.64/26`. Its range is `192.168.1.64` to `192.168.1.127`. The hosts are `192.168.1.65` to `192.168.1.126`.
6. A CIDR text such as `192.168.1.77/26` has host bits set. A strict parser rejects it, because the network is not named correctly. A lenient parser clears the host bits. The tool you write has both modes.

## 4. IPv6 addresses

1. An IPv6 address has 128 bits. You write it as eight groups of four hexadecimal digits that you separate with colons: `2001:0db8:0000:0000:0000:0000:0000:0001`. The architecture is RFC 4291.
2. RFC 5952 gives the recommended text form:
   1. Use lower-case letters.
   2. Remove leading zeros in each group.
   3. Replace the longest run of two or more zero groups with `::`. If two runs have the same length, replace the first one.
   4. Never use `::` for only one zero group.
3. `::` can appear one time only. If it appeared twice, the parser could not know how many groups each one stands for.
4. So `2001:0db8:0000:0000:0000:0000:0000:0001` is `2001:db8::1`. And `2001:db8:0:1:1:1:1:1` stays as it is.
5. IPv6 has three kinds of address: unicast (one interface), multicast (a group) and anycast (the nearest of a group). IPv6 has no broadcast address. Multicast does that job (RFC 4291).
6. The interface identifier is the lower 64 bits for almost all unicast addresses (RFC 4291). So the usual subnet is a `/64`. A site gets a larger block, for example a `/48` or a `/56`, and cuts it into `/64` subnets (RFC 6177).
7. Important blocks:

| Block | Name | Source |
| --- | --- | --- |
| `::1/128` | loopback | RFC 4291 |
| `::/128` | unspecified address | RFC 4291 |
| `fe80::/10` | link-local unicast (valid on one link only) | RFC 4291 |
| `fc00::/7` | unique local addresses (ULA), the private IPv6 range | RFC 4193 |
| `2000::/3` | global unicast | IANA IPv6 address space registry |
| `ff00::/8` | multicast | RFC 4291 |
| `::ffff:0:0/96` | IPv4-mapped addresses | RFC 4291 |
| `64:ff9b::/96` | IPv4/IPv6 translation (NAT64) | RFC 6052 |
| `2001:db8::/32` | documentation | RFC 3849 (updated by RFC 9637) |
| `3fff::/20` | documentation (larger block) | RFC 9637 |

8. A link-local address is valid on one link only. So the same text `fe80::1` can name different interfaces on a host with two links. You add a zone identifier to make it clear: `fe80::1%eth0` (RFC 4007). RFC 9844 (2025) defines how users enter zone identifiers in user interfaces. It obsoletes RFC 6874.
9. A host configures its address in one of three ways:
   1. Stateless address autoconfiguration (SLAAC, RFC 4862): the host builds the address from the router prefix.
   2. DHCPv6, now RFC 9915 (January 2026), which obsoletes RFC 8415.
   3. Manual configuration.
10. A host that has many addresses must choose one as the source address. RFC 6724 defines the default address selection rules. RFC 10076 (November 2026) updates them for unique local addresses.
11. Temporary addresses protect privacy. A host makes a new random interface identifier from time to time. RFC 8981 is the current document. It obsoletes RFC 4941.

## 5. Private and special-purpose ranges

1. Some blocks have a special meaning. The IANA special-purpose registries list them. RFC 6890 defines the registries. RFC 8190 updates them.
2. The registries are the source of truth. They change over time. For example, the IPv4 registry shows `192.88.99.0/24` as "Deprecated (6to4 Relay Anycast)". Read the registry when you need an exact answer.
3. Important IPv4 blocks:

| Block | Name | Source |
| --- | --- | --- |
| `10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16` | private use | RFC 1918 |
| `100.64.0.0/10` | shared address space for carrier-grade NAT | RFC 6598 |
| `127.0.0.0/8` | loopback | IANA registry |
| `169.254.0.0/16` | link-local | RFC 3927 |
| `192.0.2.0/24`, `198.51.100.0/24`, `203.0.113.0/24` | documentation (TEST-NET-1, -2, -3) | RFC 5737 |
| `198.18.0.0/15` | benchmarking | RFC 2544 |
| `224.0.0.0/4` | multicast | IANA multicast registry |
| `240.0.0.0/4` | reserved | IANA registry |
| `255.255.255.255/32` | limited broadcast | IANA registry |
| `0.0.0.0/8` | "this network" | IANA registry |

4. Private addresses are not routed on the public Internet. Many networks use the same `192.168.1.0/24`. Two such networks that you join by a VPN will conflict. Plan the address space before you connect networks.
5. Use the documentation blocks in examples, books and tests. A reader who copies an example then cannot reach a real host by accident.
6. A link-local IPv4 address (`169.254.x.x`) on a host usually means that DHCP did not answer. The host chose an address by itself (RFC 3927) after it checked for a conflict (RFC 5227).
7. The `classify` function in this module uses a short table of these blocks. It uses your `lookup` function, because the most specific block must win.

## 6. Subnetting

1. To subnet means to cut a network into smaller networks with a longer prefix. Each extra prefix bit doubles the number of subnets and halves their size.
2. A `/24` cut into `/26` subnets gives four networks of 64 addresses: `192.168.0.0/26`, `192.168.0.64/26`, `192.168.0.128/26` and `192.168.0.192/26`.
3. The step between the subnets is `2^(32 - new_prefix)`.

```python
def subnets_v4(network, prefix, new_prefix):
    step = 1 << (32 - new_prefix)
    count = 1 << (new_prefix - prefix)
    return [network + i * step for i in range(count)]
```

4. Variable-length subnet masks (VLSM) mean that one parent block has subnets of different sizes. For example, give a `/26` to a team of 50 hosts and a `/30` to a router link. Allocate the biggest subnets first, so that every subnet starts on a boundary that fits its size.
5. A good plan leaves room to grow. Summarise the subnets of one site under one prefix, so that the router outside needs one route and not many. This is route aggregation. RFC 4632 describes it.
6. IPv6 subnetting is the same operation, with `/64` as the usual leaf. A `/48` has 65536 subnets of size `/64`.

## 7. Finding the link-layer address: ARP and Neighbor Discovery

1. A frame on an Ethernet link needs the 48-bit hardware (MAC) address of the next hop. IP only knows the IP address of the next hop. A protocol must translate it.
2. In IPv4 this protocol is the Address Resolution Protocol (ARP, RFC 826). The host sends a broadcast "who has 192.0.2.1?". The owner answers with a unicast reply. The host stores the result in a neighbor cache.
3. In IPv6 this job belongs to Neighbor Discovery (ND, RFC 4861). It uses ICMPv6 messages. A Neighbor Solicitation (type 135) asks. A Neighbor Advertisement (type 136) answers. A solicitation goes to a solicited-node multicast address, so not every host on the link must look at it.
4. ND also has Router Solicitation (type 133) and Router Advertisement (type 134). A router advertises its prefixes so that hosts can do SLAAC. A host also learns its default router this way.
5. Neighbor Unreachability Detection checks that a neighbor is still reachable. This is why a neighbor entry can change from `REACHABLE` to `STALE` to `FAILED`.
6. Both ARP and ND have no authentication in their basic form. A host on the same link can send false answers and become the "man in the middle". Switch features such as dynamic ARP inspection and RA guard reduce this risk. Do not trust the local link as a security boundary.
7. A host that takes an IPv4 address checks if another host already uses it. This is IPv4 Address Conflict Detection (RFC 5227).
8. ARP and ND work on one link only. A router does not forward them. For a destination in another network, the host resolves the address of the router, not of the destination.

```
ip neigh show
192.0.2.1 dev eth0 lladdr 02:00:5e:00:53:01 REACHABLE
192.0.2.55 dev eth0 lladdr 02:00:5e:00:53:37 STALE
2001:db8::1 dev eth0 lladdr 02:00:5e:00:53:01 router REACHABLE
```

(This output is a sample. The addresses are from the documentation blocks.)

## 8. MTU and fragmentation

1. The Maximum Transmission Unit (MTU) is the biggest IP packet that a link carries without splitting it. A usual Ethernet link has an MTU of 1500 bytes. Check it with `ip link show`.
2. IPv4 allows a router to fragment a packet that is too big for the next link. The destination host reassembles the fragments. A packet with the Don't Fragment (DF) bit set is not fragmented. The router drops it instead (RFC 791).
3. Every IPv4 host must accept packets of up to 576 bytes after reassembly (RFC 791). This is why the default IPv4 maximum segment size (MSS) of TCP is 536, that is 576 minus 40 bytes of headers (RFC 9293).
4. IPv6 does not allow a router to fragment a packet. Only the source host can fragment, with a Fragment header (RFC 8200). Every IPv6 link must have an MTU of at least 1280 bytes. The default TCP MSS for IPv6 is 1220 (RFC 9293).
5. Fragments are a problem. If one fragment is lost, the whole packet is lost. Many firewalls and load balancers drop fragments. So modern protocols try to avoid fragmentation. For example, DNS software limits UDP answers to 1232 bytes (RFC 9715).
6. Path MTU discovery (PMTUD) finds the smallest MTU on the path:
   1. The sender sends packets with DF set (IPv4) or always (IPv6).
   2. A router that cannot forward a packet drops it and sends an ICMP message back: "Fragmentation Needed" in IPv4 (RFC 1191), "Packet Too Big" in IPv6 (RFC 8201).
   3. The sender lowers its packet size.
7. If a firewall drops these ICMP messages, the sender never learns the limit. Small packets work and big packets disappear. This is an MTU black hole. The sign is a connection that starts and then stalls when the first big packet is sent.
8. Packetization Layer PMTUD (RFC 4821, RFC 8899) does not depend on ICMP. The transport protocol probes with bigger packets and uses the result.
9. A common work-around is MSS clamping: a router that tunnels or that has a smaller MTU rewrites the TCP MSS option in the handshake.
10. Test the path from a shell. The size 1472 plus 28 bytes of headers makes an IPv4 packet of 1500 bytes.

```
ping -M do -s 1472 192.0.2.1
```

## 9. The routing table and longest-prefix match

1. A host or router has a routing table. Each entry has a destination prefix, a next hop (a gateway) or an interface, and a metric.
2. For each packet, the system selects the entry whose prefix contains the destination address. If more than one entry matches, the entry with the longest prefix wins. This is the longest-prefix match rule (RFC 4632).
3. The default route is `0.0.0.0/0` (IPv4) or `::/0` (IPv6). It has prefix length 0, so it matches everything and loses against every other match.
4. Example table:

```
default via 192.0.2.1 dev eth0
10.0.0.0/8 via 192.0.2.254 dev eth0
10.1.0.0/16 via 192.0.2.10 dev eth0
192.0.2.0/24 dev eth0 scope link
```

| Destination | Matching entries | Winner |
| --- | --- | --- |
| `10.1.2.3` | `default`, `10.0.0.0/8`, `10.1.0.0/16` | `10.1.0.0/16` via `192.0.2.10` |
| `10.9.9.9` | `default`, `10.0.0.0/8` | `10.0.0.0/8` via `192.0.2.254` |
| `192.0.2.77` | `default`, `192.0.2.0/24` | `192.0.2.0/24`, direct (no gateway) |
| `203.0.113.5` | `default` | `default` via `192.0.2.1` |

5. An entry with no `via` is "on-link". The host sends the packet to the destination itself and resolves its MAC address with ARP or ND. An entry with `via` sends the packet to the gateway.
6. A lookup is a search for the maximum over all matches. The order of the table does not matter. Real routers use tries and special hardware, but the result is the same.
7. This rule is the reason why you can add a more specific route to override a general one. For example, a VPN client adds `10.0.0.0/8` and keeps the default route to the Internet.
8. The `ip` tool shows what the kernel will do:

```
ip addr show
ip -6 addr show
ip route show
ip -6 route show
ip route get 203.0.113.5
```

`ip route get` runs the lookup for one destination. It prints the route, the source address and the interface.

9. Routes come from three places: the interface configuration (connected routes), the administrator (static routes), and routing protocols. Routing protocols such as OSPF (RFC 2328 for IPv4, RFC 5340 for IPv6) and IS-IS work inside one organisation. The Border Gateway Protocol (BGP-4, RFC 4271) works between organisations (autonomous systems).
10. A router forwards a packet and decreases the IPv4 Time to Live (TTL) or the IPv6 Hop Limit by one. A packet with the value 0 is dropped. This stops routing loops. `traceroute` uses this behavior.

## 10. NAT

1. Network Address Translation (NAT) changes the addresses in a packet while it passes a router. The most common form is Network Address and Port Translation (NAPT, RFC 3022): many hosts with private addresses share one public address.
2. The router keeps a translation table. For an outgoing connection it replaces the source address and port, and it stores the pair. Replies are matched with the table and changed back.
3. A packet that arrives from outside with no table entry has no owner. The router drops it, unless an administrator made a port forward (a fixed entry).
4. NAT breaks the end-to-end model. Two hosts behind two NAT devices cannot connect directly. Protocols use helper techniques (STUN, ICE, relays) to work around this. RFC 4787 states the behavior that a NAT must have for UDP.
5. Carrier-grade NAT puts a second layer of NAT in the network of the provider. It uses `100.64.0.0/10` (RFC 6598).
6. IPv6 was designed so that every host has a global address, so it does not need NAT for address shortage. NAT64 (RFC 6146) lets IPv6-only clients reach IPv4 servers. It uses the prefix `64:ff9b::/96` (RFC 6052).
7. NAT is not a firewall. A drop of unsolicited inbound packets is a side effect of the table, not a security policy. A host behind NAT still sends data out, and malware uses that. Use an explicit stateful firewall rule set.

## 11. Common problems and signs

| Sign | Likely cause |
| --- | --- |
| Address `169.254.x.x` on an interface | DHCP gave no answer |
| Small requests work, large transfers stall | MTU black hole (section 8) |
| Hosts on the same site cannot reach each other | wrong prefix length or wrong netmask |
| Two networks cannot be joined | overlapping private ranges |
| IPv6 address works in the browser but not in a script | missing zone identifier on a link-local address |
| `Network is unreachable` | no route matches, and there is no default route |

## Project tasks

The file `netcalc.py` has several functions and one table. The `main` function and the `SPECIAL_BLOCKS` table are complete. All other functions have a `TODO(n)` mark.

1. **`parse_address` (`TODO(1)`)**. Return `(4, value)` or `(6, value)`. Split the IPv4 text on dots. Check every octet. For IPv6, handle one `::`, groups of 1 to 4 hex digits, and exactly 8 groups in total. Raise `ValueError` for bad text. The tests compare good addresses with `ipaddress` and try many bad strings.
2. **`format_address` (`TODO(2)`)**. IPv4 gives dotted decimal. IPv6 follows RFC 5952: find the longest zero run of two groups or more and replace it with `::`.
3. **`parse_cidr` (`TODO(3)`)**. Split on `/`. Check the prefix length against 32 or 128. In strict mode, reject set host bits. In lenient mode, clear them. Return a `Network`.
4. **`netmask`, `num_addresses`, `last_address`, `host_range` (`TODO(4)`)**. Use the bit operations of section 3. For IPv4 `/30` and shorter, the host range leaves out the network and broadcast addresses. For `/31` and `/32`, it uses all addresses.
5. **`contains` (`TODO(5)`)**. Compare the prefix bits with a shift. An address of the other IP version is never in the network.
6. **`subnets` (`TODO(6)`)**. Return the subnets in address order. Raise `ValueError` if the new prefix is shorter than the old one or longer than the address size.
7. **`lookup` (`TODO(7)`)**. The routes are a list of `(cidr_text, next_hop)`. Return the next hop of the longest matching prefix, or `None`. The order of the list must not matter.
8. **`classify` (`TODO(8)`)**. Use `lookup` with `SPECIAL_BLOCKS` and return the name. Without a match, return `public` for IPv4 and `global-unicast` for IPv6.

## Run the tests

```
cd solution
make test
```

Expected last line for `solution/`: `30 passed, 0 failed`.

In `project/` before your work, the last line is `1 passed, 29 failed`. The command exits with a non-zero code while a test fails.

## Common mistakes

- You accept `01.2.3.4` or `1.2.3`. Reject both. Different programs read them in different ways.
- You use `int(x)` on the octets without a check. `int(" 1")`, `int("+1")` and `int("١")` are all valid in Python. Check with `isascii()` and `isdigit()`.
- You count `2^(32-p) - 2` hosts for every prefix. A `/31` and a `/32` are exceptions.
- You forget that `::` can stand for one group, and that `1:2:3:4:5:6:7:8::` is wrong.
- You compress one single zero group in IPv6 output. RFC 5952 says not to do it.
- You return the first matching route and not the longest one.
- You compare an IPv4 address with an IPv6 network. The versions must be equal.
- You treat NAT as a firewall.

## Going further

1. Add the netmask form: parse `192.168.1.0/255.255.255.0` and reject masks with holes such as `255.0.255.0`.
2. Write `summarize(networks)`, which merges adjacent networks into the smallest list of CIDR blocks (route aggregation).
3. Add IPv4-mapped IPv6 (`::ffff:192.0.2.1`) to the parser. Read the formats in RFC 4291.
4. Write `ip route get` for a table in a text file: read lines such as `10.1.0.0/16 via 192.0.2.10 dev eth0` and answer a destination.

## Verification status

- `make test` in `solution/`: `30 passed, 0 failed` (Python 3.13.5). The same tests also pass with Python 3.15.3 in a container (`Ran 30 tests ... OK`).
- `make test` in `project/`: `1 passed, 29 failed` (the stubs fail as intended).
- `diff -r project/tests solution/tests`: no difference.
- `make clean` in both folders removes `__pycache__`. No build output stays.
- RFC status was read on rfc-editor.org on 2026-12-16. The IANA special-purpose registries were read on the same day (IPv4 registry updated 2026-12-08, IPv6 registry updated 2025-10-09).
- NOT RUN: `ip addr`, `ip route` and `ping -M do` outputs in this lesson are samples with documentation addresses. No test calls them.

## Sources

- https://www.rfc-editor.org/info/rfc791 : IPv4, DF bit, 576-byte minimum reassembly size (checked 2026-12-16).
- https://www.rfc-editor.org/info/rfc8200 : IPv6 specification (STD 86), obsoletes RFC 2460, no router fragmentation, Fragment header, 1280-byte minimum MTU (checked 2026-12-16).
- https://www.rfc-editor.org/info/rfc4632 : CIDR, obsoletes RFC 1519, longest-match forwarding (checked 2026-12-16).
- https://www.rfc-editor.org/info/rfc3021 : `/31` prefixes on point-to-point links (checked 2026-12-16).
- https://www.rfc-editor.org/info/rfc4291 : IPv6 addressing architecture, address types, 64-bit interface identifier, no broadcast (checked 2026-12-16).
- https://www.rfc-editor.org/info/rfc5952 : IPv6 text representation rules (checked 2026-12-16).
- https://www.rfc-editor.org/info/rfc4193 : unique local addresses `fc00::/7` (checked 2026-12-16).
- https://www.rfc-editor.org/info/rfc3849 and https://www.rfc-editor.org/info/rfc9637 : IPv6 documentation prefixes `2001:db8::/32` and `3fff::/20`; RFC 9637 updates RFC 3849 (checked 2026-12-16).
- https://www.rfc-editor.org/info/rfc4007 and https://www.rfc-editor.org/info/rfc9844 : IPv6 zone identifiers; RFC 9844 obsoletes RFC 6874 (checked 2026-12-16).
- https://www.rfc-editor.org/info/rfc4862 , https://www.rfc-editor.org/info/rfc9915 , https://www.rfc-editor.org/info/rfc6724 , https://www.rfc-editor.org/info/rfc10076 , https://www.rfc-editor.org/info/rfc8981 : SLAAC, DHCPv6 (obsoletes RFC 8415), address selection and its update, temporary addresses (obsoletes RFC 4941) (checked 2026-12-16).
- https://www.rfc-editor.org/info/rfc6177 : IPv6 address assignment to end sites (checked 2026-12-16).
- https://www.rfc-editor.org/info/rfc6890 and https://www.rfc-editor.org/info/rfc8190 : special-purpose address registries (checked 2026-12-16).
- https://www.iana.org/assignments/iana-ipv4-special-registry/iana-ipv4-special-registry.xhtml : IPv4 special-purpose blocks and names, including the deprecated `192.88.99.0/24` (checked 2026-12-16).
- https://www.iana.org/assignments/iana-ipv6-special-registry/iana-ipv6-special-registry.xhtml : IPv6 special-purpose blocks, including `3fff::/20` (checked 2026-12-16).
- https://www.iana.org/assignments/ipv6-address-space/ipv6-address-space.xhtml : `2000::/3` global unicast (checked 2026-12-16).
- https://www.iana.org/assignments/multicast-addresses/multicast-addresses.xhtml : IPv4 multicast `224.0.0.0/4` (checked 2026-12-16).
- https://www.rfc-editor.org/info/rfc1918 , https://www.rfc-editor.org/info/rfc6598 , https://www.rfc-editor.org/info/rfc3927 , https://www.rfc-editor.org/info/rfc5737 , https://www.rfc-editor.org/info/rfc2544 , https://www.rfc-editor.org/info/rfc5227 : private, shared, link-local, documentation and benchmarking blocks; address conflict detection (checked 2026-12-16).
- https://www.rfc-editor.org/info/rfc826 and https://www.rfc-editor.org/info/rfc4861 : ARP; IPv6 Neighbor Discovery, ICMPv6 types 133 to 136, neighbor unreachability detection (checked 2026-12-16).
- https://www.rfc-editor.org/info/rfc1191 , https://www.rfc-editor.org/info/rfc8201 , https://www.rfc-editor.org/info/rfc4821 , https://www.rfc-editor.org/info/rfc8899 : path MTU discovery for IPv4 and IPv6, packetization layer PMTUD (RFC 8201 obsoletes RFC 1981) (checked 2026-12-16).
- https://www.rfc-editor.org/info/rfc9293 : default MSS 536 (IPv4) and 1220 (IPv6) (checked 2026-12-16).
- https://www.rfc-editor.org/info/rfc9715 : 1232-byte limit for DNS over UDP (checked 2026-12-16).
- https://www.rfc-editor.org/info/rfc3022 , https://www.rfc-editor.org/info/rfc4787 , https://www.rfc-editor.org/info/rfc6146 , https://www.rfc-editor.org/info/rfc6052 : NAPT, UDP NAT behavior, NAT64, the `64:ff9b::/96` prefix (checked 2026-12-16).
- https://www.rfc-editor.org/info/rfc2328 , https://www.rfc-editor.org/info/rfc5340 , https://www.rfc-editor.org/info/rfc4271 : OSPFv2, OSPFv3, BGP-4 (checked 2026-12-16).
- https://man7.org/linux/man-pages/man8/ip-route.8.html , https://man7.org/linux/man-pages/man8/ip-address.8.html , https://man7.org/linux/man-pages/man8/ip-neighbour.8.html : the `ip` commands used in the lesson (page exists; options not read in full) (checked 2026-12-16).
- https://docs.python.org/3.13/library/ipaddress.html : the reference module used by the tests (checked 2026-12-16).

Content without a source is the author's own design. The 1500-byte Ethernet MTU and the statement that a switch feature such as dynamic ARP inspection reduces ARP spoofing are not confirmed against a primary source here.
