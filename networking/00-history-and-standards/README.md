# Internet Standards: Who Writes Them, How They Fit Together, and How to Read Them

> **Level:** Beginner · **Time:** 2-3 hours (reading module, no code) · **Checked against:** the RFC Editor and IANA on 2026-12-16

## What you will get

This module explains where networking rules come from. You learn who writes the standards for the Internet and the Web. You learn the OSI model and the TCP/IP model, and where they help and where they mislead. You get a timeline from ARPANET to HTTP/3. You get a table of the current core RFCs, with the older RFC that each one replaced. You learn how to read an RFC and how to check that it is still current.

The module has no project and no code. It has exercises with answers at the end.

## What you will learn

- Name the organizations that write network standards and say what each one produces.
- Explain how an RFC goes from an idea to a standard, and what the RFC categories mean.
- Use the OSI model and the TCP/IP model to describe a protocol, and explain why real protocols do not fit the layers exactly.
- Place the main protocols on a timeline and name the current RFC for each.
- Read an RFC: find the status, the replaced documents, the requirement words, the security section and the IANA section.
- Check in two minutes that an RFC is not obsolete.

## Before you start

You need no special skill. You know that a program can send data to another computer. You have a web browser or a command shell with `curl`. You use `curl` and `jq` only for the optional check in section 8.

## 1. Who makes the standards

1. No single company or government owns the Internet protocols. Several open bodies write the documents. Each body has its own area.
2. The Internet Engineering Task Force (IETF) writes the core protocols of the Internet: IP, TCP, UDP, DNS, TLS, HTTP, QUIC and many others. Its documents are RFCs.
3. The IEEE 802 committee writes the standards for local and metropolitan networks. The best known are 802.3 (Ethernet) and 802.11 (wireless LAN, "Wi-Fi"). These standards cover the link layer and the physical layer.
4. The World Wide Web Consortium (W3C) writes Web standards. A finished W3C standard is a "W3C Recommendation".
5. The Web Hypertext Application Technology Working Group (WHATWG) maintains the HTML Standard and related Web standards. It publishes "Living Standards". A living standard has no version number. The text changes all the time, and the WHATWG also publishes numbered snapshots.
6. The Internet Assigned Numbers Authority (IANA) keeps the registries: protocol numbers, port numbers, DNS record types, special address blocks, TLS parameters, and many more. A standard says "IANA assigns this value", and IANA keeps the list.
7. The International Organization for Standardization (ISO) wrote the OSI model. ISO and ITU-T standards are less common for Internet protocols.
8. A protocol in your program can use rules from many bodies. A web page request uses Ethernet or Wi-Fi (IEEE), IP and TCP (IETF), TLS (IETF), HTTP (IETF) and HTML (WHATWG).

## 2. How the IETF works

1. The IETF is open. Anyone can join a mailing list, read the drafts and send comments. Work happens in working groups (WGs). A working group has a charter, mailing list and chairs. Working groups are grouped in areas, for example "Transport" and "Security".
2. A new idea often starts as a Birds of a Feather (BOF) session. The BOF decides if enough interest exists to make a working group.
3. A proposal is an Internet-Draft. It is a working document that anyone can submit. An Internet-Draft is not a standard. It can change or die at any time. Do not use it as a final source.
4. The IETF decides with "rough consensus". It does not vote. The chairs judge if the group agrees on the main points and if objections were heard and handled. RFC 7282 explains the idea.
5. After the group agrees, the draft goes through the review of the Internet Engineering Steering Group (IESG). Reviewers from other areas comment. The Internet Architecture Board (IAB) gives long-term guidance on the architecture. The Internet Research Task Force (IRTF) is for long-term research.
6. A document that passes the review goes to the RFC Editor. The RFC Editor edits it, assigns a number and publishes it. The number never changes, and the text of an RFC never changes after publication. A mistake gets a corrected new RFC, or an erratum (a note that is kept beside the RFC).
7. The current RFC Editor Model is RFC 9920 (February 2026). It obsoletes RFC 9280. The RFC Series Working Group (RSWG) proposes policy. The RFC Series Approval Board (RSAB) approves it. The RFC Production Center (RPC) edits and publishes the documents.
8. The IETF Intellectual Property Rights rules are in RFC 8179. The meeting and working group rules are in BCP 25 (RFC 2418 is part of it). The IETF process page lists them all.

## 3. RFC categories and streams

1. "RFC" means "Request for Comments". The name is from 1969. RFC 1 (April 1969) is "Host Software". Today an RFC is a permanent document in a numbered series. Many RFCs are not standards.
2. Four streams feed the series (RFC 7841):
   1. The IETF stream. This is the largest. It needs IETF rough consensus (RFC 8789).
   2. The IAB stream, for architecture documents.
   3. The IRTF stream, for research.
   4. The Independent Submission stream, for documents outside the IETF.
3. Each RFC has a status. The status says how much trust the community has in the text:

| Status | Meaning |
| --- | --- |
| Internet Standard | Mature and widely used. It has a number in the STD series. |
| Proposed Standard | A stable specification. It is the usual level for a new protocol. Most RFCs that run the Internet are here. |
| Best Current Practice (BCP) | Rules for operation or for the IETF process. It has a number in the BCP series. |
| Informational | Useful information. It is not a standard. |
| Experimental | A test. The IETF does not say that it should be deployed. |
| Historic | No longer recommended. |

4. In 2011, RFC 6410 reduced the standards track to two maturity levels: Proposed Standard and Internet Standard. Older RFCs can still show "Draft Standard". It is an old level that was removed. Treat a Draft Standard (for example RFC 4291 for IPv6 addressing) as a stable specification.
5. A "Proposed Standard" is not a draft. HTTP/2 (RFC 9113), QUIC (RFC 9000) and TLS 1.3 are Proposed Standards. They run most of the Web.
6. Some documents join a subseries. STD 97 is RFC 9110 (HTTP Semantics). STD 7 is RFC 9293 (TCP). STD 86 is RFC 8200 (IPv6). BCP 14 is RFC 2119 with RFC 8174, the requirement words.
7. The standards process itself is BCP 9. The base document is RFC 2026. Later RFCs changed parts of it.

## 4. IANA and the registries

1. A protocol has fields that need agreed values: a port number, a record type, a cipher suite, an option code. Two groups must not use the same value for different things. A registry solves this.
2. Each RFC that creates a registry has an "IANA Considerations" section. It says who may add values and by which rule (for example "Standards Action" or "First Come First Served"). RFC 8126 explains the rules.
3. Registries that you will meet in this course:
   1. The service name and port number registry, with the well-known ports (for example 443 for HTTPS).
   2. The DNS parameters registry, with the record types and response codes.
   3. The IPv4 and IPv6 special-purpose address registries (RFC 6890, updated by RFC 8190).
   4. The TLS parameters registry, with cipher suites and extensions.
4. A registry is the living truth. An RFC shows a snapshot of a table at publication time. If the RFC and the registry differ, the registry is current. Read the registry first for numbers.
5. IANA also keeps the root zone database of the DNS. The rules for names and for address allocation belong to other organizations in the same ecosystem.
6. IEEE and IETF agreed on how to share MAC address and protocol identifier space. RFC 9542 (April 2024) describes it. It obsoletes RFC 7042.

## 5. The OSI model and the TCP/IP model

1. A layered model splits a network function into steps. Each layer uses the service of the layer below and gives a service to the layer above. A layer on one host talks to the same layer on the other host with its own protocol.
2. The Open Systems Interconnection (OSI) model has seven layers:

| Layer | Name | Job | Example |
| --- | --- | --- | --- |
| 7 | Application | the protocol of the application | HTTP, DNS, SMTP |
| 6 | Presentation | data format, encryption | TLS (partly), character coding |
| 5 | Session | dialog control | (little used as an own layer) |
| 4 | Transport | end-to-end delivery between processes | TCP, UDP, QUIC |
| 3 | Network | addressing and routing between networks | IP, ICMP |
| 2 | Data link | delivery on one link | Ethernet, Wi-Fi, ARP |
| 1 | Physical | signals on the medium | copper, fiber, radio |

3. The TCP/IP model (also called the Internet model) has four or five layers. It grew from the protocols. It is not a design before the fact:

| TCP/IP layer | OSI layers | Examples |
| --- | --- | --- |
| Application | 5, 6, 7 | HTTP, DNS, TLS, SSH |
| Transport | 4 | TCP, UDP, QUIC |
| Internet | 3 | IPv4, IPv6, ICMP |
| Link | 1, 2 | Ethernet, Wi-Fi |

4. Encapsulation: each layer adds its header (and sometimes a trailer) in front of the data from the layer above. A web request is an HTTP message inside a TLS record, inside a TCP segment, inside an IP packet, inside an Ethernet frame. The receiver removes the headers in the reverse order.
5. Names for the unit of data: a frame at the link layer, a packet at the Internet layer, a segment (TCP) or a datagram (UDP) at the transport layer, a message at the application layer. Many people use "packet" for all of them. Be exact when it matters.
6. People say "layer 2 switch", "layer 3 router", "layer 4 load balancer" and "layer 7 load balancer". The numbers are from the OSI model. They are common language in operations, so you must know them.
7. Real protocols do not fit the layers in a clean way:
   1. TLS runs on top of TCP, but it gives encryption, which is presentation or session in OSI.
   2. QUIC is a transport protocol that runs on top of UDP and has TLS 1.3 inside it (RFC 9000, RFC 9001).
   3. ARP uses the link layer to find addresses for the Internet layer.
   4. A VPN puts IP packets inside other IP packets.
   5. HTTP is an application protocol, but it is also the transport for other protocols, such as DNS over HTTPS.
8. The Internet architecture documents say the same. RFC 1958 (1996) describes the principles. One of them is that functions are best done in the end hosts and not in the network (the end-to-end argument). RFC 9413 (2023) discusses how to keep protocols robust over time.
9. Use the layers as a tool to find a fault. If a name does not resolve, the fault is not in the Ethernet cable. If a page loads slowly after a redirect, the fault is not in routing. Do not use the layers as a rule that a protocol must follow.

## 6. A timeline

The dates are the publication dates of the RFCs, as the RFC Editor shows them.

| Year | Event |
| --- | --- |
| 1969 | RFC 1 (April). The installation of the ARPANET begins in September (RFC 801). Its base host-to-host protocol is the Network Control Protocol (NCP). |
| 1980 | UDP, RFC 768 (August). |
| 1981 | IP, RFC 791, and TCP, RFC 793 (September). RFC 801 (November) plans the move from NCP to TCP/IP. |
| 1983 | The ARPANET switches from NCP to TCP/IP on 1 January 1983. The first DNS documents, RFC 882 and RFC 883 (November). |
| 1987 | DNS becomes the version that is still used: RFC 1034 and RFC 1035 (November). |
| 1993 | CIDR, RFC 1519 (September), stops the growth of the routing table. |
| 1995 | The first IPv6 specification, RFC 1883 (December). |
| 1996 | HTTP/1.0, RFC 1945 (May). |
| 1997 | HTTP/1.1, RFC 2068 (January). RFC 2616 (June 1999) replaced it. |
| 1998 | The updated IPv6 specification, RFC 2460 (December). |
| 1999 | TLS 1.0, RFC 2246 (January). It is now Historic. |
| 2008 | TLS 1.2, RFC 5246 (August). |
| 2011 | WebSocket, RFC 6455 (December). |
| 2014 | HTTP/1.1 is split into RFC 7230 to RFC 7235 (June). |
| 2015 | HTTP/2, RFC 7540 (May). |
| 2016 | DNS over TLS, RFC 7858 (May). |
| 2017 | The IPv6 specification becomes an Internet Standard: RFC 8200 (July). |
| 2018 | TLS 1.3, RFC 8446 (August). DNS over HTTPS, RFC 8484 (October). |
| 2021 | TLS 1.0 and 1.1 are deprecated, RFC 8996 (March). QUIC, RFC 9000, 9001 and 9002 (May). |
| 2022 | HTTP is rewritten by topic: RFC 9110, 9111, 9112 (HTTP/1.1), 9113 (HTTP/2) and 9114 (HTTP/3) (June). A new TCP specification, RFC 9293 (August). |
| 2026 | TLS 1.3 is republished as RFC 9846 (July). It obsoletes RFC 8446 and also RFC 5246 (TLS 1.2). |

1. The dates before 1990 are from the RFC Editor index. The switch on 1 January 1983 is the date in the plan of RFC 801.
2. Look at the pattern. A protocol is published, it is used, it is found to have problems, and a new RFC replaces it. TCP needed 41 years from RFC 793 (1981) to the consolidated RFC 9293 (2022). The protocol was in use all that time. The new RFC collected the fixes of many other RFCs in one place.
3. The Web protocols moved fast in recent years: HTTP/2 in 2015, QUIC and HTTP/3 in 2021 and 2022. Browsers and large servers deploy a new protocol a few years after the RFC, and sometimes before it.

## 7. The current core RFCs

This table was checked on rfc-editor.org on 2026-12-16. "Replaced" means that the RFC obsoletes the older one. "Updated by" means that other RFCs change parts of the text, but the RFC is still valid.

| Area | Current RFC | What it replaced | Notes |
| --- | --- | --- | --- |
| IPv4 | RFC 791 | RFC 760 | updated by RFC 2474 and RFC 6864, among others |
| IPv6 | RFC 8200 (STD 86) | RFC 2460 (which replaced RFC 1883) | updated by RFC 9673 (hop-by-hop options) |
| ICMP and ICMPv6 | RFC 792; RFC 4443 | - | RFC 4443 is an Internet Standard |
| CIDR | RFC 4632 (BCP 122) | RFC 1519 | longest-match forwarding |
| IPv6 neighbor discovery | RFC 4861 | RFC 2461 | updated by several later RFCs (for example RFC 9926, 2026) |
| TCP | RFC 9293 (STD 7) | RFC 793, RFC 879, RFC 2873, RFC 6093, RFC 6429, RFC 6528, RFC 6691 | the old text is Historic as a base |
| UDP | RFC 768 | - | updated by RFC 9868 (transport options, 2025) |
| DNS | RFC 1034 and RFC 1035 | RFC 882 and RFC 883 | updated by many RFCs, for example RFC 2181, RFC 2308, RFC 6891, RFC 8482 |
| DNS terminology | RFC 9499 | RFC 8499 | |
| DNS over TLS, HTTPS, QUIC | RFC 7858; RFC 8484; RFC 9250 | - | all Proposed Standards |
| TLS 1.3 | RFC 9846 (July 2026) | RFC 8446, and also RFC 5246 (TLS 1.2), RFC 5077, RFC 6961, RFC 7627, RFC 8422 | it also sets new requirements for TLS 1.2 implementations |
| TLS 1.0 and 1.1 | RFC 8996 | - | deprecates both versions |
| Service identity in TLS | RFC 9525 | RFC 6125 | not checked in this module by a full text read; the status is from the RFC Editor |
| HTTP semantics | RFC 9110 (STD 97) | RFC 7230 to RFC 7235 (the parts that apply), RFC 2818 and others | |
| HTTP caching | RFC 9111 (STD 98) | RFC 7234 | |
| HTTP/1.1 | RFC 9112 (STD 99) | RFC 7230 | updated by RFC 9931 (2026) |
| HTTP/2 | RFC 9113 | RFC 7540 | HPACK is still RFC 7541 |
| HTTP/3 and QPACK | RFC 9114; RFC 9204 | - | |
| QUIC | RFC 9000, RFC 9001, RFC 9002 | - | with RFC 8999 (version-independent properties) and RFC 9369 (QUIC version 2) |
| WebSocket | RFC 6455 | - | |
| Happy Eyeballs | RFC 8305 | RFC 6555 | |
| DHCPv6 | RFC 9915 | RFC 8415 | |
| Special-purpose address registries | RFC 6890 | RFC 5735 and others | updated by RFC 8190 |
| IPv6 documentation prefixes | RFC 3849 and RFC 9637 | - | RFC 9637 updates RFC 3849 and adds `3fff::/20` |

1. Notice how often the answer is "the old RFC was replaced". A blog post or a book that quotes RFC 793, RFC 2616, RFC 7540, or RFC 8446 as "the standard" is out of date. The ideas are often the same, but the details can differ.
2. TLS 1.3 shows this clearly. RFC 8446 was the TLS 1.3 specification from 2018. In July 2026, RFC 9846 replaced it. It also obsoletes the TLS 1.2 specification (RFC 5246) and puts new rules for TLS 1.2 into one document. The protocol on the wire is the same TLS 1.3. The document changed, with clarifications and corrections.
3. HTTP shows the opposite. The protocol versions (HTTP/1.1, HTTP/2, HTTP/3) stay. The meaning of the methods, status codes and headers is now in one document, RFC 9110. Each version has a short document for its message format.
4. "Updated by" is a softer link than "obsoleted by". The updated RFC stays the base document. You must read the updates too. The RFC Editor page of the RFC lists them.
5. An RFC number is not a version number. Higher is newer, but a new RFC does not replace an older one unless it says "Obsoletes".

## 8. How to read an RFC

1. Use the RFC Editor page `https://www.rfc-editor.org/info/rfcNNNN`. It shows the status, the dates, "Obsoletes", "Obsoleted by", "Updates", "Updated by" and the errata. The text of the RFC has only the "Obsoletes" and "Updates" lines of its own time. It cannot show later changes.
2. Read the first page. It has the category, the date, the list of authors and the lines "Obsoletes" and "Updates". The Abstract is a short summary. The "Status of This Memo" says if the RFC is a standard.
3. Read the Introduction. Many RFCs also have "Terminology" or "Requirements Language".
4. The requirement words are written in capital letters: MUST, MUST NOT, SHOULD, SHOULD NOT, MAY. RFC 2119 defined them, and RFC 8174 says that they have this meaning only in capital letters. A MUST is an absolute rule for an implementation that wants to conform. A SHOULD can have a valid reason to break it, and you must understand the cost.
5. Find the parts that you need. For a protocol, they are the message formats (often in ASCII diagrams or in ABNF, the grammar of RFC 5234), the state machine and the rules for errors.
6. Always read "Security Considerations". It lists known attacks and what an implementation must do. Many RFCs also have "Privacy Considerations".
7. Read "IANA Considerations". It names the registries and the values that the document uses. You find the numbers (types, codes, ports) there.
8. Look at the References. "Normative" references are needed to understand the text. "Informative" references are for more background.
9. Look at the errata on the RFC Editor page. An erratum can be "Verified" (the editors agree), "Reported", or "Held for Document Update". Do not ignore a verified erratum.
10. To check for newer documents, go to the RFC Editor page and look at "Obsoleted by" and "Updated by". The Datatracker (`datatracker.ietf.org/doc/rfcNNNN/`) also shows the working group and the history.
11. A fast check from a shell. The RFC Editor serves the metadata of each RFC as JSON:

```
curl -s https://www.rfc-editor.org/rfc/rfc793.json | jq '{title, status, obsoleted_by, updated_by}'
```

   The result for RFC 793 includes `"obsoleted_by": ["RFC9293"]`. The command needs Internet access and `jq`. It is for your own use. Nothing in this module runs it for you.

12. A worked example. You read in an old guide that "TCP keepalive is defined in RFC 793". Then:
   1. Open the info page of RFC 793. It says "Obsoleted by RFC 9293".
   2. Open RFC 9293. The table of contents has "3.8.4. TCP Keep-Alives". It says that keepalives must be off by default, and that the default idle interval must be at least two hours.
   3. Now you have the current rule, and the old guide can be ignored for this point.
13. RFC 9293 has a section "Changes from RFC 793". Many replacing RFCs have such a section. Read it to see what changed and why.

## Exercises

These are reading exercises. Each answer is at the end of the list.

1. Which body writes the standard for Ethernet? Which body writes HTTP? Which body keeps the list of port numbers?
2. A colleague says that "RFC 2616 is the HTTP/1.1 standard". Find the correct documents and write the RFC numbers.
3. A document has the status "Informational". Can you call it an Internet Standard? Why or why not?
4. What is the difference between "Obsoletes" and "Updates"?
5. A DNS server runs on TCP port 853. Which standard describes it, and which registry lists the port?
6. A web page loads through a CDN with HTTP/3. List the layers from the network cable to the page, with one protocol for each layer.
7. A tutorial says "UDP is defined in RFC 768 and has no updates". Check the claim.
8. Find the current RFC for IPv6 and say what it replaced.

Answers:

1. IEEE 802.3. The IETF (RFC 9110 and related RFCs). IANA.
2. RFC 9110 (semantics), RFC 9111 (caching) and RFC 9112 (HTTP/1.1 messages). RFC 7230 to RFC 7235 replaced RFC 2616 in 2014, and RFC 9110 to RFC 9112 replaced those in 2022.
3. No. An Informational RFC is not on the standards track. "Internet Standard" is a status of its own.
4. "Obsoletes" means the new RFC replaces the old one. "Updates" means the old RFC stays valid, with changes in the new one.
5. DNS over TLS, RFC 7858. The IANA service name and port number registry.
6. Link: Ethernet or Wi-Fi. Internet: IP. Transport: UDP (and QUIC on top of it). Security inside QUIC: TLS 1.3. Application: HTTP/3, then HTML from the WHATWG HTML Standard.
7. The claim is out of date. RFC 9868 (October 2025) updates RFC 768 with transport options. Always check "Updated by".
8. RFC 8200. It replaced RFC 2460. RFC 9673 updates it.

## Common mistakes

- You cite an obsolete RFC (RFC 793, RFC 2616, RFC 7540, RFC 8446) without checking.
- You think that every RFC is a standard. Check the status.
- You think that "Draft Standard" means a draft. It was a mature maturity level that the IETF has removed.
- You treat an Internet-Draft as a source. It is a work in progress.
- You read a table of values in an RFC and not in the registry.
- You use the OSI layers as strict rules. Real protocols cross layers.
- You use "layer 7" and "application protocol" as exact words. "Layer 7" in a product name often means "the load balancer reads HTTP".
- You read only the first page of an RFC and skip Security Considerations.

## Going further

1. Pick one protocol that you use every day. Find the RFC, read the abstract and the "Obsoletes" and "Updated by" lines, and write a short note on what changed.
2. Read RFC 9293, section 5 ("Changes from RFC 793"). List five changes.
3. Look at the IANA service name and port number registry. Find five ports that you know and five that you do not know.
4. Read RFC 7282 and write down the difference between "rough consensus" and a majority vote.

## Verification status

- This module has no code and no tests. There is no `project/` or `solution/`.
- Every RFC status, "obsoleted by" line, date and STD or BCP number in the tables was read from the RFC Editor on 2026-12-16 (the info pages and the JSON metadata). The STD numbers 7, 86, 97, 98 and 99 and BCP 122 were read from the header of the RFC text. STD numbers of RFC 791, RFC 768 and RFC 1035 were not checked, so the tables do not show them.
- The statements about the IETF process come from the IETF process pages and from the RFCs named in the text. The statements about W3C, WHATWG and IEEE 802 come from their web sites.
- Not confirmed: the ISO origin of the OSI model (ISO/IEC 7498-1) was not checked in a primary source. The date of the first IETF meeting is not stated in this module for that reason.
- Not confirmed: the status of each erratum that this lesson mentions is a general description. The text does not claim a number of errata for any RFC.

## Sources

- https://www.ietf.org/process/ : working groups, BOFs, Internet-Drafts, the review and publication path, the process documents BCP 9 and BCP 25 (checked 2026-12-16).
- https://www.rfc-editor.org/info/rfc2026 and https://www.rfc-editor.org/info/rfc6410 : the Internet standards process (BCP 9) and the two maturity levels (checked 2026-12-16).
- https://www.rfc-editor.org/info/rfc7282 : rough consensus (checked 2026-12-16).
- https://www.rfc-editor.org/info/rfc7841 and https://www.rfc-editor.org/info/rfc8789 : RFC streams; the IETF stream needs IETF rough consensus (checked 2026-12-16).
- https://www.rfc-editor.org/info/rfc9920 : the RFC Editor Model, version 3, February 2026, obsoletes RFC 9280, roles of RSWG, RSAB and RPC (checked 2026-12-16).
- https://www.rfc-editor.org/info/rfc8179 : IETF intellectual property rights (status read; text not read in full) (checked 2026-12-16).
- https://www.rfc-editor.org/info/rfc8700 : history of the RFC series (status read; text not read in full) (checked 2026-12-16).
- https://www.rfc-editor.org/info/rfc1 : RFC 1, April 1969 (checked 2026-12-16).
- https://www.rfc-editor.org/info/rfc801 : the NCP to TCP/IP transition plan, 1 January 1983; ARPANET installation began in September 1969 (checked 2026-12-16).
- https://www.rfc-editor.org/info/rfc2119 and https://www.rfc-editor.org/info/rfc8174 : requirement words in capital letters (BCP 14) (checked 2026-12-16).
- https://www.rfc-editor.org/info/rfc5234 : ABNF, Internet Standard (checked 2026-12-16).
- https://www.rfc-editor.org/info/rfc8126 : guidelines for IANA considerations (status read; text not read in full) (checked 2026-12-16).
- https://www.iana.org/assignments/ : the list of IANA registries (checked 2026-12-16).
- https://www.rfc-editor.org/info/rfc6890 and https://www.rfc-editor.org/info/rfc8190 : special-purpose address registries (checked 2026-12-16).
- https://www.rfc-editor.org/info/rfc9542 : IEEE 802 parameters, obsoletes RFC 7042 (checked 2026-12-16).
- https://www.ieee802.org/ : IEEE 802 LAN/MAN Standards Committee, working groups 802.3 (Ethernet) and 802.11 (wireless LAN) (checked 2026-12-16).
- https://www.w3.org/standards/about/ : W3C Recommendations are standards (checked 2026-12-16).
- https://whatwg.org/faq : WHATWG, living standards without version numbers, snapshots (checked 2026-12-16).
- https://www.rfc-editor.org/info/rfc1958 and https://www.rfc-editor.org/info/rfc9413 : architectural principles of the Internet; maintaining robust protocols (checked 2026-12-16).
- https://www.rfc-editor.org/info/rfc9293 : TCP, STD 7, obsoletes RFC 793, RFC 879, RFC 2873, RFC 6093, RFC 6429, RFC 6528, RFC 6691; section 3.8.4 and section 5 (checked 2026-12-16).
- https://www.rfc-editor.org/info/rfc793 , https://www.rfc-editor.org/info/rfc768 , https://www.rfc-editor.org/info/rfc791 , https://www.rfc-editor.org/info/rfc760 , https://www.rfc-editor.org/info/rfc9868 : TCP obsoleted by RFC 9293; UDP updated by RFC 9868; IPv4 and its predecessor (checked 2026-12-16).
- https://www.rfc-editor.org/info/rfc8200 , https://www.rfc-editor.org/info/rfc2460 , https://www.rfc-editor.org/info/rfc1883 , https://www.rfc-editor.org/info/rfc9673 : IPv6 (STD 86), predecessors, update (checked 2026-12-16).
- https://www.rfc-editor.org/info/rfc4632 and https://www.rfc-editor.org/info/rfc1519 : CIDR (BCP 122) and its predecessor (checked 2026-12-16).
- https://www.rfc-editor.org/info/rfc1034 , https://www.rfc-editor.org/info/rfc1035 , https://www.rfc-editor.org/info/rfc882 , https://www.rfc-editor.org/info/rfc883 , https://www.rfc-editor.org/info/rfc9499 : DNS specifications and terminology (checked 2026-12-16).
- https://www.rfc-editor.org/info/rfc7858 , https://www.rfc-editor.org/info/rfc8484 , https://www.rfc-editor.org/info/rfc9250 : encrypted DNS (checked 2026-12-16).
- https://www.rfc-editor.org/info/rfc9846 : TLS 1.3, July 2026, obsoletes RFC 8446, RFC 5246, RFC 5077, RFC 6961, RFC 7627 and RFC 8422 (checked 2026-12-16).
- https://www.rfc-editor.org/info/rfc8446 , https://www.rfc-editor.org/info/rfc5246 , https://www.rfc-editor.org/info/rfc2246 , https://www.rfc-editor.org/info/rfc4346 , https://www.rfc-editor.org/info/rfc8996 : earlier TLS versions and their status (RFC 2246 and RFC 4346 are Historic) (checked 2026-12-16).
- https://www.rfc-editor.org/info/rfc9525 and https://www.rfc-editor.org/info/rfc6125 : service identity in TLS; RFC 9525 obsoletes RFC 6125 (checked 2026-12-16).
- https://www.rfc-editor.org/info/rfc9110 , https://www.rfc-editor.org/info/rfc9111 , https://www.rfc-editor.org/info/rfc9112 , https://www.rfc-editor.org/info/rfc9113 , https://www.rfc-editor.org/info/rfc9114 , https://www.rfc-editor.org/info/rfc9204 , https://www.rfc-editor.org/info/rfc9931 : current HTTP documents (STD 97, 98, 99), RFC 9931 updates RFC 9112 (checked 2026-12-16).
- https://www.rfc-editor.org/info/rfc1945 , https://www.rfc-editor.org/info/rfc2068 , https://www.rfc-editor.org/info/rfc2616 , https://www.rfc-editor.org/info/rfc7230 , https://www.rfc-editor.org/info/rfc7540 , https://www.rfc-editor.org/info/rfc7541 : older HTTP documents and their status (checked 2026-12-16).
- https://www.rfc-editor.org/info/rfc9000 , https://www.rfc-editor.org/info/rfc9001 , https://www.rfc-editor.org/info/rfc9002 , https://www.rfc-editor.org/info/rfc8999 , https://www.rfc-editor.org/info/rfc9369 : QUIC (checked 2026-12-16).
- https://www.rfc-editor.org/info/rfc6455 , https://www.rfc-editor.org/info/rfc8305 , https://www.rfc-editor.org/info/rfc6555 : WebSocket; Happy Eyeballs version 2, which obsoletes RFC 6555 (checked 2026-12-16).
- https://www.rfc-editor.org/info/rfc9915 , https://www.rfc-editor.org/info/rfc8415 , https://www.rfc-editor.org/info/rfc4861 , https://www.rfc-editor.org/info/rfc9926 , https://www.rfc-editor.org/info/rfc3849 , https://www.rfc-editor.org/info/rfc9637 : DHCPv6, neighbor discovery and its update, documentation prefixes (checked 2026-12-16).
- https://www.rfc-editor.org/rfc/rfc793.json : the metadata endpoint of the RFC Editor that the `curl` example uses (checked 2026-12-16).

Content without a source is the author's own design. The exercises and their answers are the author's own.
