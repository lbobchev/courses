# Network Security: Firewalls, Segmentation, VPNs, and Zero Trust

> **Level:** Intermediate · **Time:** 5-7 hours · **Tested with:** Python 3.13.5 and Python 3.15.3 (standard library only), on Linux. The `nftables` examples are not run (see Verification status).

## What you will build

You write `fwrules.py`, a rule evaluator for a packet filter. It reads a small rule file with ordered allow and deny rules. Each rule has a protocol, a source network in CIDR form, a destination network, and a port range. The file also has a default policy. Your program decides what happens to one packet. It also finds shadowed rules: rules that can never match because an earlier rule already catches every packet that they would match.

This project does not change a real firewall. The tests only call your functions and read text files. The lesson shows the matching `nftables` rules, so that you can use the same ideas on a real host.

This lab is for authorized, local use only. The lesson is about defense.

## What you will learn

- Explain how a stateless filter and a stateful firewall differ.
- Apply a default deny policy, and order rules so that the first match gives the right result.
- Design network segments and the rules between them.
- Explain why Network Address Translation (NAT) is not a firewall.
- Compare WireGuard and IPsec for a VPN.
- Explain the zero trust architecture of NIST SP 800-207 and the role of service identity and mutual TLS.
- Name the classes of DDoS attacks and the filter that stops address spoofing (BCP 38).
- Describe the risks in DNS and BGP, and how RPKI helps.

## Before you start

### Prerequisites (skills)

- You can write Python functions and dataclasses.
- You know what an IP address, a CIDR prefix such as `192.0.2.0/24`, a port, and a TCP connection are.
- You can use a Linux shell.

### Setup

1. Install Python 3.13 or newer and `make`. No other package is needed.
2. Go to the project folder.

   ```
   cd project
   ```

3. Run the tests. They fail until you finish the tasks.

   ```
   make test
   ```

4. To try your evaluator by hand, run these commands after you finish the tasks.

   ```
   python3 fwrules.py tests/fixtures/web.rules --packet "tcp 203.0.113.9 192.0.2.10 443"
   python3 fwrules.py tests/fixtures/shadowed.rules
   ```

All addresses in this module come from the documentation ranges (RFC 5737 for IPv4, RFC 3849 for IPv6). The `ipaddress` module of Python is allowed in this module.

## 1. What a packet filter sees

1. A packet filter looks at the header of each packet. The main fields are the protocol, the source address, the destination address, and for TCP and UDP the source and destination port.
2. A rule is a set of conditions and an action: allow (accept), deny (drop), or reject (drop and send an error). A drop gives the sender no answer, and the sender must wait for a timeout. A reject gives a fast "refused" or ICMP error.
3. A stateless filter judges each packet alone. To allow a reply, you must write a rule for the reply packets as well. This is simple and fast, but the rules for replies are wide.
4. A stateful firewall keeps a table of connections (connection tracking). A packet that belongs to a connection that the firewall allowed is accepted without a new rule check. The usual rule is: allow established and related packets, and check new connections against the rules.
5. A firewall for applications (a Layer 7 firewall or a web application firewall) reads the content of the traffic. It is a different tool. This module is about Layer 3 and Layer 4 filters.
6. On Linux, the packet filter is in the kernel. The tool `nftables` is the current front end. It replaces `iptables` and its relatives (`ip6tables`, `arptables`, `ebtables`). The `iptables` command is still found on many systems, often as a compatibility layer on top of `nftables`.

## 2. Default deny and rule order

1. The default policy is the action for a packet that no rule matches. A default deny policy is the safe choice: you list what is allowed, and all else is blocked. A default allow policy needs you to list everything bad, and the list is never complete.
2. In most packet filters, the first matching rule decides, and the later rules are not checked. This means that the order is part of the meaning.
3. Put the specific rules before the general rules. A narrow deny before a wide allow gives "all except these". A wide allow before a narrow deny makes the deny useless.
4. A rule is shadowed when an earlier rule matches every packet that the rule would match. A shadowed rule is dead code. It often shows a mistake: the author thought that the rule had an effect.
5. If the earlier rule has the same action, the later rule is redundant. If the actions differ, the later rule is in conflict: the author wanted a different result and does not get it. A conflict is more dangerous.
6. The project uses this rule file format:

```
default deny
allow tcp 198.51.100.0/24 192.0.2.10/32 22
allow tcp any 192.0.2.10/32 80-443
deny tcp any 192.0.2.10/32 8080
allow icmp any any any
```

7. The fields are: action, protocol (`tcp`, `udp`, `icmp`, or `any`), source, destination, and destination ports (`any`, one port, or a range `low-high`). A `#` starts a comment. Ports are valid only for `tcp` and `udp`.
8. To check whether rule B is covered by rule A, compare each field. A covers B when A's protocol is `any` or equal, A's source and destination networks contain B's, and A's port range contains B's. A network is contained when it is a subnet of the other. An IPv4 network never covers an IPv6 network.

```python
def network_covers(outer, inner):
    if outer is None:
        return True
    if inner is None:
        return False
    return inner.version == outer.version and inner.subnet_of(outer)
```

9. The function `find_shadowed` checks each rule against the earlier rules and reports the first one that covers it. The check is a sufficient test for one earlier rule at a time. Two earlier rules can together hide a later rule even if neither does alone. This case is in "Going further".

## 3. Rules in `nftables`

1. `nftables` groups rules in chains, and chains in tables. A chain that is attached to a hook of the kernel (such as `input`) is a base chain. It has a priority and a policy.
2. This ruleset protects one host. It is a default deny policy for incoming traffic, with a rule for the established connections.

```
table inet filter {
  chain input {
    type filter hook input priority filter; policy drop;
    ct state established,related accept
    ct state invalid drop
    iifname "lo" accept
    ip protocol icmp icmp type echo-request accept
    ip6 nexthdr icmpv6 accept
    ip saddr 198.51.100.0/24 tcp dport 22 accept
    tcp dport { 80, 443 } accept
  }
}
```

3. The family `inet` covers both IPv4 and IPv6. `policy drop` is the default deny. The line `ct state established,related accept` is the stateful part.
4. ICMPv6 is needed for IPv6 to work: Neighbor Discovery, router advertisements, and Packet Too Big messages all use it. A rule that drops all ICMPv6 breaks the network. Allow the needed types.
5. Do not drop all ICMP in IPv4. The "fragmentation needed" message is needed for path MTU discovery (RFC 1191).
6. Check a file before you load it, without a change: `nft -c -f ruleset.nft`. Load with `nft -f ruleset.nft`. Show the active rules with `nft list ruleset`.
7. Before you change a firewall on a remote host, plan a way back. A rule that blocks your own SSH connection locks you out. Test on a console or use a timed rollback.
8. Compare with the project rule file. The line `allow tcp 198.51.100.0/24 192.0.2.10/32 22` is the same idea as `ip saddr 198.51.100.0/24 tcp dport 22 accept`. The project has no connection tracking, so it models the rules for new connections only.
9. A host firewall protects one host. A network firewall sits between segments. Use both. A host rule set remains correct when a network rule is wrong.

## 4. Segmentation

1. A flat network lets each host talk to each other host. If an attacker controls one host, the attacker can try all others. This is lateral movement.
2. Segmentation splits the network into zones. Traffic between zones passes a filter. A common design has these zones: the Internet, a DMZ (demilitarized zone) with the public servers, an application zone, a data zone with the databases, and a management zone.
3. Use the principle of least privilege between zones. The web servers may call the application servers on one port. The application servers may call the database on one port. No path goes from the Internet to the database.
4. Deny the traffic that goes outward as well. A server that cannot make outgoing connections to the Internet is harder to use for data theft and for a reverse shell.
5. Tools for segmentation: VLANs and subnets with filter rules between them, cloud security groups and network ACLs, Kubernetes `NetworkPolicy`, and host firewalls. Micro-segmentation goes down to single workloads.
6. Keep the management network separate. Administration protocols (SSH, RDP, database consoles) must not be open to the Internet. Use a VPN or a bastion host with strong authentication.
7. Write the allowed flows in a table: source zone, destination zone, protocol, port, and the reason. The table is the specification of the firewall. A reviewer can check it, and a test can check the rule file against it.

## 5. NAT is not a firewall

1. Network Address Translation (NAT) changes the addresses in the packet headers. The common form lets many hosts with private addresses (RFC 1918) share one public address. RFC 3022 describes Traditional NAT. RFC 4787 gives requirements for UDP NAT behavior.
2. A NAT device keeps a table of connections to translate the replies. A packet from the outside that does not match an entry is not forwarded. This is a side effect, and many people call it security.
3. NAT is not a security control, for these reasons:
   - The behavior is not a promise. It depends on the device and its settings. Some devices forward unknown packets, and some allow port forwarding rules or UPnP.
   - An attacker in the middle, or a host inside the network that runs malware, makes an outgoing connection, and the table lets the replies in.
   - NAT does not look at what a connection does, only that it exists.
   - IPv6 usually has no NAT. Hosts have global addresses. A stateful firewall with default deny for incoming traffic gives the protection.
4. Use a firewall for security. Use NAT, if you need it, to save addresses.

## 6. VPNs: WireGuard and IPsec

1. A virtual private network (VPN) makes an encrypted tunnel between two networks or between a host and a network. The traffic that passes the Internet is protected for confidentiality and integrity.
2. IPsec is a set of protocols at the IP layer. RFC 4301 describes the architecture. It has a policy database (which traffic is protected), security associations (the keys and algorithms for one direction), and two traffic protocols: Encapsulating Security Payload (ESP) and Authentication Header (AH). The key exchange protocol IKEv2 is in RFC 7296, which is an Internet Standard. IPsec is old and widely supported, also on routers and in clouds. It has many options, so the setup is complex.
3. WireGuard is a modern VPN. It has a small code base and a fixed set of cryptographic algorithms. The handshake uses the Noise protocol framework (the pattern `Noise_IKpsk2_25519_ChaChaPoly_BLAKE2s`) with Curve25519, ChaCha20-Poly1305, and BLAKE2s. All packets go over UDP. A WireGuard host does not answer a packet that it cannot authenticate, so a scan finds no open port. It is part of the Linux kernel and exists for other systems too.
4. In WireGuard, each peer has a key pair. A peer list says which public key may send from which IP ranges (`AllowedIPs`). The same list is the routing table for the tunnel.

```
[Interface]
PrivateKey = <the private key of this host>
Address = 192.0.2.1/24
ListenPort = 51820

[Peer]
PublicKey = <the public key of the peer>
AllowedIPs = 192.0.2.2/32
```

5. Never put a real private key in a repository or in a ticket. The values in angle brackets above are placeholders.
6. WireGuard has an optional pre-shared key. It adds a symmetric layer, for example as an additional protection against a future quantum computer. The default is an all-zero value if you do not set one.
7. A VPN does not make the network safe. It extends the network. A client with a VPN can reach the whole network that the tunnel gives it. Combine it with segmentation and the zero trust ideas of section 7.
8. Choose by the need. For a site-to-site link with standard routers or a cloud gateway, IPsec is the usual choice. For a simple link between Linux hosts, laptops, or containers, WireGuard is simple to run. Always use current algorithms and update the software.

## 7. Zero trust architecture

1. The old model is "a hard shell and a soft inside". A host that is inside the network is trusted. This fails when an attacker gets inside once, when staff work from home, and when the services are in a cloud.
2. NIST Special Publication 800-207, "Zero Trust Architecture" (August 2020, final), defines zero trust as a set of ideas that move the defense from the network perimeter to users, assets, and resources. It says that trust is never given only because of the network location.
3. The publication lists seven basic tenets. In short:
   1. All data sources and computing services are resources.
   2. All communication is secured, wherever the network location is.
   3. Access to one resource is granted for one session, and with the least privilege.
   4. Access follows a dynamic policy that uses the identity of the client, the state of the asset, and other attributes.
   5. The enterprise measures the integrity and the security posture of all assets.
   6. Authentication and authorization are dynamic and enforced before access.
   7. The enterprise collects data about assets, network traffic, and access requests, and uses it to improve its policy.
4. The logical components are the Policy Engine (it decides), the Policy Administrator (it sets up or ends the path), and the Policy Enforcement Point (it opens and closes the connection). The Policy Engine and the Policy Administrator together form the Policy Decision Point.
5. Zero trust is not a product. It is a way to plan. The network still has firewalls and segments. The change is that the rules use identity, device state, and context, and not only an address.
6. In practice, you do these steps: list the resources and the flows, give each user and each workload a strong identity, require authentication on each request, use short-lived credentials, log every access decision, and remove the broad "allow the inside" rules.
7. A firewall rule that allows the whole `10.0.0.0/8` to a database is a perimeter rule. A zero trust rule says that this one service, with this identity, on a managed host, may connect on this port.

## 8. Service identity and mutual TLS

1. In TLS, the client checks the certificate of the server. In mutual TLS (mTLS), the server also asks for a certificate from the client, and checks it. Each side proves who it is.
2. With mTLS, a service can allow only known callers. This works at the transport layer, and the address of the caller is not the basis of trust. It also encrypts the traffic.
3. The hard part is to give each workload a certificate and to renew it. A workload in a container has no fixed address and no long life.
4. SPIFFE (Secure Production Identity Framework for Everyone) is a set of standards for workload identity. A SPIFFE ID is a URI in the form `spiffe://trust-domain/workload-identifier`, for example `spiffe://acme.example/billing/payments`. The trust domain is the root of trust of one system.
5. A SPIFFE Verifiable Identity Document (SVID) proves the identity. It has the formats X.509-SVID (a certificate with the SPIFFE ID in the URI field of the Subject Alternative Name) and JWT-SVID (a signed token). A workload gets its SVIDs and the trust bundles from the SPIFFE Workload API, usually through a local Unix socket. SPIRE is the reference implementation.
6. Certificates for workloads are short-lived (hours). The workload gets a new one before the old one ends. A stolen credential has little time to be used.
7. Many service meshes use the same idea and run mTLS between the sidecars or the node agents. The application code does not change.
8. Service identity also gives the policy a better key: "the `payments` service may call the `ledger` service", and not "the address `10.4.2.17` may call port 8443".
9. The TLS version in new work is TLS 1.3, which RFC 9846 (July 2026) now specifies. It obsoletes RFC 8446.

## 9. DDoS and address spoofing

1. A denial of service (DoS) attack tries to make a service unavailable. A distributed attack (DDoS) uses many sources.
2. Three classes of DDoS attacks:
   - **Volumetric**: fill the link of the victim with traffic. Examples: UDP floods and reflection attacks.
   - **Protocol (state exhaustion)**: use up the state in hosts and devices. The SYN flood sends many TCP SYN packets and fills the table of half-open connections. RFC 4987 describes the SYN flood and its mitigations, for example SYN cookies.
   - **Application layer**: send many valid-looking requests that are costly to answer, for example an HTTP flood or a request for a heavy search.
3. A reflection attack uses a third server. The attacker sends a small request with the victim's address as the source. The server sends a large answer to the victim. Open DNS resolvers and some UDP services give large amplification.
4. Address spoofing is needed for a reflection attack. The attacker sends packets with a forged source address.
5. BCP 38 (RFC 2827, "Network Ingress Filtering") is the main defense at the source. A network operator drops the packets that leave a customer network with a source address that does not belong to the customer. RFC 3704 (BCP 84) extends the method for networks with many providers, and RFC 8704 is a newer update that describes Enhanced Feasible-Path Unicast Reverse Path Forwarding. On Linux, `rp_filter` does a simple form of the check for a host.
6. The effect of BCP 38 depends on many operators. A host owner cannot rely on it. Other defenses are needed:
   - Do not run an open resolver or an open UDP service that amplifies.
   - Use a content delivery network or a scrubbing service for volumetric attacks.
   - Use rate limits, connection limits, and timeouts in servers and proxies.
   - Keep spare capacity, and use autoscaling with a cost limit.
   - Prepare a plan: who decides, who calls the provider, and how you tell the users.
7. RFC 4732 (Internet Denial-of-Service Considerations) is a good reading list for the topic.

## 10. DNS and BGP risks

1. DNS was designed without authentication. An attacker who can forge an answer (cache poisoning) can send users to the wrong server. DNSSEC adds signatures to the data. It proves that the data are from the zone owner. It does not encrypt the queries. Encrypted transport (DNS over TLS, DNS over HTTPS) protects the path between the client and the resolver.
2. Other DNS risks: a dangling record that points to a service that you no longer own (subdomain takeover), a zone transfer that is open to all, and a resolver that is open to the Internet.
3. The Border Gateway Protocol (BGP) tells the networks of the Internet which paths lead to which prefixes. RFC 4271 defines BGP-4. BGP trusts what a neighbor says. A network that announces a prefix that it does not own (a hijack), or announces a path that it should not (a route leak), can send traffic to the wrong place.
4. The Resource Public Key Infrastructure (RPKI) is the main defense. RFC 6480 describes the architecture. A holder of an address block signs a Route Origin Authorization (ROA): "this Autonomous System (AS) may announce this prefix, with this maximum length". RFC 9582 is the current profile of the ROA.
5. A router checks each announcement against the validated ROAs and gets the result `valid`, `invalid`, or `not found`. This is Route Origin Validation (ROV). RFC 6811 defines the validation, and RFC 8210 defines the protocol between the validator and the router. An operator can drop the `invalid` announcements.
6. RPKI checks the origin of a route only. It does not check the whole path. Work on path validation (ASPA, for example) goes on. RFC 9234 adds roles to BGP sessions to help to prevent route leaks. BGP security needs many operators. A small organization can publish ROAs for its own prefixes, and can choose a provider that does ROV.
7. A developer sees BGP risks as an outage or a traffic redirect that they cannot fix. TLS with certificate checks protects the content if the traffic goes the wrong way. Short DNS TTLs and many providers help with the recovery.

## Project tasks

All code is in `project/fwrules.py`. Each task has a `TODO(n)`.

1. `parse_ports(text, lineno)`: parse `any`, `80`, and `1000-2000`. Raise `RuleError` for bad text, a reversed range, or a port above 65535.
2. `parse_rules(text)`: parse the rule file into a `RuleSet`. Skip comments and blank lines. The default policy is `deny` when no line sets it. Raise `RuleError` with the line number for each kind of mistake that the tests list.
3. `rule_matches(rule, packet)`: compare the protocol, the source, the destination, and the port. A rule with ports does not match a packet without a port.
4. `decide(ruleset, packet)`: the first matching rule decides. Return `Decision(action, index)`. Use `None` as the index for the default policy.
5. `ports_cover(outer, inner)` and `rule_covers(outer, inner)`: decide whether one rule covers all the packets of another.
6. `find_shadowed(ruleset)`: report each rule that an earlier rule covers, with the kind `redundant` or `conflict`.

The command-line function `main` is complete. It prints the decision for one packet, or the list of shadowed rules. The exit code of the shadow check is 1 when it finds one.

## Run the tests

```
cd solution
make test
```

The last line for `solution/` is `32 passed, 0 failed`. In `project/`, the first run shows `0 passed, 32 failed`.

The tests check: the parser and its error messages, the first match rule, the default policy, port range edges, IPv4 and IPv6 separation, ICMP packets, the order of rules, the shadow report for a sample file, and the command-line output.

## Common mistakes

- **Default allow.** You must list every bad thing, and you will miss one. Use default deny.
- **A wide allow before a narrow deny.** The deny never runs. Run the shadow check on each change.
- **Dropping all ICMP.** Path MTU discovery and IPv6 break. Allow the needed types.
- **Trusting NAT.** NAT is a side effect, not a control.
- **Opening the management ports to the Internet.** Use a VPN or a bastion host.
- **A VPN as the only control.** A client in the VPN can reach all. Add segmentation and identity.
- **Long-lived shared secrets.** Use short-lived certificates and identities per workload.
- **A change on a remote host with no way back.** Use a rollback timer or a console.
- **Real keys in examples.** Use placeholders.

## Going further

1. Find rules that are hidden by two or more earlier rules together, for example `allow tcp 10.0.0.0/9` and `allow tcp 10.128.0.0/9` before `deny tcp 10.0.0.0/8`. Use the `ipaddress` function `collapse_addresses`.
2. Add a state table to `decide`: a packet that is a reply to an allowed connection is allowed. Write a test with a TCP flow.
3. Write a function that converts the rule file into an `nftables` ruleset text. Check it with `nft -c -f` on a machine that has `nft`.
4. Write a "flow table" file (zone, zone, protocol, port) and a test that checks that your rule file allows exactly these flows.

## Verification status

- `make test` in `solution/` with Python 3.13.5: `32 passed, 0 failed`.
- `make test` in `solution/` with Python 3.15.3 (Docker image `python:3.15-slim`, `--network none`): `32 passed, 0 failed`.
- `make test` in `project/` with Python 3.13.5: `0 passed, 32 failed` (the exit code is not 0).
- `diff -r project/tests solution/tests`: no difference.
- The SP 800-207 tenets were read in the text of the final publication (PDF) on 2026-12-16.
- NOT RUN: the `nftables` ruleset and the `nft` commands in this lesson, because `nft` is not installed on the test machine. The syntax is not confirmed against the wiki page, which the fetch tool could not read (a bot check). Check it with `man nft` and `nft -c -f` before use.
- NOT RUN: the WireGuard configuration (no WireGuard tools on the test machine). The configuration shows the format only.
- No test changes a real firewall.

## Sources

- https://csrc.nist.gov/pubs/sp/800/207/final - NIST SP 800-207, "Zero Trust Architecture", final, August 2020, with the authors and the abstract (checked 2026-12-16).
- https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-207.pdf - the seven tenets of section 2.1, and the terms Policy Engine, Policy Administrator, Policy Enforcement Point, and Policy Decision Point (checked 2026-12-16).
- https://spiffe.io/docs/latest/spiffe-about/spiffe-concepts/ - the SPIFFE ID format `spiffe://trust domain/workload identifier`, the trust domain, and the SVID (checked 2026-12-16).
- https://github.com/spiffe/spiffe/blob/main/standards/SPIFFE.md - the SVID formats (X.509-SVID, JWT-SVID, WIT-SVID) and the Workload API on a local socket (checked 2026-12-16). The statement that SPIRE is the reference implementation is the author's knowledge and is not confirmed on these pages.
- https://www.wireguard.com/protocol/ - Noise IKpsk2, Curve25519, ChaCha20-Poly1305, BLAKE2s, UDP transport, no answer to unauthenticated packets, the optional pre-shared key (checked 2026-12-16).
- https://www.wireguard.com/ - the project is in the Linux kernel and exists on other systems (checked 2026-12-16).
- https://www.rfc-editor.org/rfc/rfc4301.html - IPsec architecture, Proposed Standard, not obsoleted, updated by RFC 6040 and RFC 7619 (checked 2026-12-16).
- https://www.rfc-editor.org/rfc/rfc7296.html - IKEv2, Internet Standard, not obsoleted (checked 2026-12-16).
- https://www.rfc-editor.org/rfc/rfc2827.html - BCP 38, network ingress filtering, not obsoleted, updated by RFC 3704 (checked 2026-12-16).
- https://www.rfc-editor.org/rfc/rfc3704.html and https://www.rfc-editor.org/rfc/rfc8704.html - BCP 84, ingress filtering for multihomed networks, updated by RFC 8704 (checked 2026-12-16).
- https://www.rfc-editor.org/rfc/rfc4987.html and https://www.rfc-editor.org/rfc/rfc4732.html - SYN flood and its mitigations; Internet DoS considerations. Both Informational, not obsoleted (checked 2026-12-16).
- https://www.rfc-editor.org/rfc/rfc6480.html - the RPKI architecture, Informational (checked 2026-12-16).
- https://www.rfc-editor.org/rfc/rfc6811.html - BGP prefix origin validation, Proposed Standard, updated by RFC 8481 and RFC 8893 (checked 2026-12-16).
- https://www.rfc-editor.org/rfc/rfc9582.html and https://www.rfc-editor.org/rfc/rfc8210.html - the ROA profile (May 2024) and the RPKI-to-router protocol (checked 2026-12-16 for the status and the title). RFC 9582 obsoletes RFC 6482 (checked 2026-12-16).
- https://www.rfc-editor.org/rfc/rfc9234.html - roles in BGP sessions to prevent route leaks (checked 2026-12-16 for the status and the title).
- https://www.rfc-editor.org/rfc/rfc4271.html - BGP-4 (checked 2026-12-16 for the status only).
- https://www.rfc-editor.org/rfc/rfc3022.html, https://www.rfc-editor.org/rfc/rfc4787.html, and https://www.rfc-editor.org/rfc/rfc1918.html - Traditional NAT (Informational), NAT UDP behavior (Best Current Practice), and private address space (checked 2026-12-16 for the status and the title).
- https://www.rfc-editor.org/rfc/rfc1191.html - Path MTU Discovery and the ICMP "fragmentation needed" message (checked 2026-12-16 for the status only).
- https://www.rfc-editor.org/rfc/rfc9846.html - TLS 1.3, July 2026, obsoletes RFC 8446 (checked 2026-12-16).
- https://www.rfc-editor.org/rfc/rfc5737.html and https://www.rfc-editor.org/rfc/rfc3849.html - the documentation address blocks (checked 2026-12-16).
- `nftables` syntax in section 3 - from the author's knowledge. The page https://wiki.nftables.org/wiki-nftables/index.php/Quick_reference-nftables_in_10_minutes could not be read: not confirmed.

Content without a source is the author's own design.
