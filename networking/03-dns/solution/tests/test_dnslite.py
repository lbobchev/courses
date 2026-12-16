import socket
import struct
import threading
import unittest

import dnslite
from dnslite import A, AAAA, CNAME, MX, NS, SOA, SRV, TXT


def wire(name):
    out = b""
    for label in name.rstrip(".").split("."):
        if label:
            out += bytes([len(label)]) + label.encode()
    return out + b"\x00"


def rr(owner, rtype, ttl, rdata):
    return owner + struct.pack("!HHIH", rtype, 1, ttl, len(rdata)) + rdata


def soa_rdata(mname="ns1.example.com", rname="hostmaster.example.com", serial=1, refresh=7200, retry=900, expire=1209600,
              minimum=300):
    return wire(mname) + wire(rname) + struct.pack("!IIIII", serial, refresh, retry, expire, minimum)


def message(qid=0x1234, flags=0x8180, questions=(), answers=(), authority=(), additional=()):
    out = struct.pack("!HHHHHH", qid, flags, len(questions), len(answers), len(authority), len(additional))
    out += b"".join(questions) + b"".join(answers) + b"".join(authority) + b"".join(additional)
    return out


def question(name, qtype=1):
    return wire(name) + struct.pack("!HH", qtype, 1)


POINTER_TO_QNAME = b"\xc0\x0c"


class Names(unittest.TestCase):
    def test_encode(self):
        self.assertEqual(dnslite.encode_name("www.example.com"), b"\x03www\x07example\x03com\x00")

    def test_trailing_dot_is_the_same_name(self):
        self.assertEqual(dnslite.encode_name("example.com."), dnslite.encode_name("example.com"))

    def test_root(self):
        self.assertEqual(dnslite.encode_name("."), b"\x00")
        self.assertEqual(dnslite.encode_name(""), b"\x00")

    def test_label_limit_is_63_bytes(self):
        dnslite.encode_name("a" * 63 + ".com")
        with self.assertRaises(ValueError):
            dnslite.encode_name("a" * 64 + ".com")

    def test_empty_label_and_non_ascii_are_rejected(self):
        for bad in ["a..b", ".example.com", "café.example"]:
            with self.assertRaises(ValueError, msg=bad):
                dnslite.encode_name(bad)

    def test_name_limit_is_255_bytes_on_the_wire(self):
        ok = ".".join(["a" * 63] * 3 + ["b" * 61])
        self.assertEqual(len(dnslite.encode_name(ok)), 255)
        with self.assertRaises(ValueError):
            dnslite.encode_name(".".join(["a" * 63] * 3 + ["b" * 62]))

    def test_decode_plain(self):
        data = b"xx" + wire("www.example.com") + b"yy"
        name, end = dnslite.decode_name(data, 2)
        self.assertEqual(name, "www.example.com")
        self.assertEqual(end, 2 + len(wire("www.example.com")))

    def test_decode_root(self):
        self.assertEqual(dnslite.decode_name(b"\x00", 0), (".", 1))

    def test_decode_pointer_and_next_offset(self):
        data = wire("example.com") + b"\x03www\xc0\x00" + b"tail"
        name, end = dnslite.decode_name(data, len(wire("example.com")))
        self.assertEqual(name, "www.example.com")
        self.assertEqual(data[end:], b"tail")

    def test_decode_pointer_to_pointer(self):
        data = wire("example.com") + b"\x03www\xc0\x00" + b"\x04mail\xc0\x0d"
        first = len(wire("example.com"))
        second = first + 6
        self.assertEqual(dnslite.decode_name(data, second)[0], "mail.www.example.com")

    def test_pointer_loop_is_rejected(self):
        with self.assertRaises(ValueError):
            dnslite.decode_name(b"\xc0\x00", 0)
        with self.assertRaises(ValueError):
            dnslite.decode_name(b"\x01a\xc0\x04\x01b\xc0\x00", 0)

    def test_forward_pointer_is_rejected(self):
        with self.assertRaises(ValueError):
            dnslite.decode_name(b"\xc0\x05\x00\x00\x00\x03abc\x00", 0)

    def test_truncated_names_are_rejected(self):
        for data in [b"\x03ab", b"\x03abc", b"\xc0", b""]:
            with self.assertRaises(ValueError, msg=data):
                dnslite.decode_name(data, 0)

    def test_reserved_label_type_is_rejected(self):
        with self.assertRaises(ValueError):
            dnslite.decode_name(b"\x40abc\x00", 0)


class BuildQuery(unittest.TestCase):
    def test_exact_bytes(self):
        expected = bytes.fromhex("1234 0100 0001 0000 0000 0000") + b"\x07example\x03com\x00" + bytes.fromhex("0001 0001")
        self.assertEqual(dnslite.build_query("example.com", A, 0x1234), expected)

    def test_recursion_desired_can_be_off(self):
        self.assertEqual(dnslite.build_query("a.b", A, 1, rd=False)[2:4], b"\x00\x00")

    def test_query_type(self):
        query = dnslite.build_query("example.com", AAAA, 7)
        self.assertEqual(query[-4:], struct.pack("!HH", 28, 1))

    def test_edns_adds_an_opt_record(self):
        query = dnslite.build_query("example.com", A, 0x1234, edns_size=1232)
        self.assertEqual(struct.unpack_from("!H", query, 10)[0], 1)
        self.assertEqual(query[-11:], b"\x00" + struct.pack("!HHIH", 41, 1232, 0, 0))

    def test_parses_back(self):
        msg = dnslite.parse_message(dnslite.build_query("Example.COM", MX, 99))
        self.assertEqual(msg.id, 99)
        self.assertFalse(msg.qr)
        self.assertTrue(msg.rd)
        self.assertEqual(msg.questions, [dnslite.Question("Example.COM", MX, 1)])


class ParseMessage(unittest.TestCase):
    def test_header_flags(self):
        msg = dnslite.parse_message(message(qid=0xBEEF, flags=0x8583, questions=[question("a.example")]))
        self.assertEqual(msg.id, 0xBEEF)
        self.assertTrue(msg.qr and msg.aa and msg.rd and msg.ra)
        self.assertFalse(msg.tc)
        self.assertEqual(msg.opcode, 0)
        self.assertEqual(msg.rcode, 3)

    def test_truncated_flag(self):
        msg = dnslite.parse_message(message(flags=0x8380, questions=[question("a.example")]))
        self.assertTrue(msg.tc)

    def test_a_record_with_compressed_owner(self):
        data = message(questions=[question("example.com")],
                       answers=[rr(POINTER_TO_QNAME, A, 300, bytes([93, 184, 216, 34]))])
        msg = dnslite.parse_message(data)
        self.assertEqual(msg.answers, [dnslite.Record("example.com", A, 1, 300, "93.184.216.34")])

    def test_aaaa(self):
        raw = socket.inet_pton(socket.AF_INET6, "2001:db8::1")
        msg = dnslite.parse_message(message(questions=[question("example.com", 28)], answers=[rr(POINTER_TO_QNAME, AAAA, 60, raw)]))
        self.assertEqual(msg.answers[0].rdata, "2001:db8::1")

    def test_cname_chain_with_compressed_targets(self):
        target = b"\x03cdn" + POINTER_TO_QNAME
        data = message(questions=[question("example.com")],
                       answers=[rr(POINTER_TO_QNAME, CNAME, 120, target),
                                rr(b"\x03cdn" + POINTER_TO_QNAME, A, 30, bytes([10, 0, 0, 1]))])
        msg = dnslite.parse_message(data)
        self.assertEqual(msg.answers[0].rdata, "cdn.example.com")
        self.assertEqual(msg.answers[1].name, "cdn.example.com")
        self.assertEqual(msg.answers[1].rdata, "10.0.0.1")

    def test_mx(self):
        rdata = struct.pack("!H", 10) + b"\x04mail" + POINTER_TO_QNAME
        msg = dnslite.parse_message(message(questions=[question("example.com", 15)], answers=[rr(POINTER_TO_QNAME, MX, 3600, rdata)]))
        self.assertEqual(msg.answers[0].rdata, (10, "mail.example.com"))

    def test_ns(self):
        msg = dnslite.parse_message(message(questions=[question("example.com", 2)],
                                            answers=[rr(POINTER_TO_QNAME, NS, 86400, wire("ns1.example.net"))]))
        self.assertEqual(msg.answers[0].rdata, "ns1.example.net")

    def test_txt_with_two_strings(self):
        rdata = b"\x0bv=spf1 -all" + b"\x05hello"
        msg = dnslite.parse_message(message(questions=[question("example.com", 16)], answers=[rr(POINTER_TO_QNAME, TXT, 60, rdata)]))
        self.assertEqual(msg.answers[0].rdata, ("v=spf1 -all", "hello"))

    def test_srv(self):
        rdata = struct.pack("!HHH", 10, 60, 5060) + wire("sip.example.com")
        msg = dnslite.parse_message(message(questions=[question("_sip._tcp.example.com", 33)],
                                            answers=[rr(POINTER_TO_QNAME, SRV, 60, rdata)]))
        self.assertEqual(msg.answers[0].rdata, dnslite.Srv(10, 60, 5060, "sip.example.com"))

    def test_soa_in_the_authority_section(self):
        data = message(flags=0x8183, questions=[question("nope.example.com")],
                       authority=[rr(wire("example.com"), SOA, 900, soa_rdata(serial=2026121601, minimum=120))])
        msg = dnslite.parse_message(data)
        self.assertEqual(msg.rcode, 3)
        self.assertEqual(msg.answers, [])
        soa = msg.authority[0].rdata
        self.assertEqual((soa.mname, soa.rname, soa.serial, soa.minimum), ("ns1.example.com", "hostmaster.example.com", 2026121601, 120))

    def test_additional_section_and_unknown_type(self):
        data = message(questions=[question("example.com")], additional=[rr(b"\x00", 41, 0, b"")] )
        msg = dnslite.parse_message(data)
        self.assertEqual(len(msg.additional), 1)
        self.assertEqual(msg.additional[0].rtype, 41)
        self.assertEqual(msg.additional[0].name, ".")
        unknown = dnslite.parse_message(message(questions=[question("example.com")], answers=[rr(POINTER_TO_QNAME, 999, 5, b"\x01\x02")]))
        self.assertEqual(unknown.answers[0].rdata, b"\x01\x02")

    def test_short_or_cut_messages_raise_value_error(self):
        good = message(questions=[question("example.com")], answers=[rr(POINTER_TO_QNAME, A, 300, bytes([1, 2, 3, 4]))])
        self.assertTrue(dnslite.parse_message(good).answers)
        for cut in [0, 5, 11, 14, 20, len(good) - 1, len(good) - 5]:
            with self.assertRaises(ValueError, msg=cut):
                dnslite.parse_message(good[:cut])

    def test_record_count_larger_than_the_data_raises(self):
        data = struct.pack("!HHHHHH", 1, 0x8180, 0, 5, 0, 0)
        with self.assertRaises(ValueError):
            dnslite.parse_message(data)


class CacheTtl(unittest.TestCase):
    def parse(self, **kwargs):
        return dnslite.parse_message(message(questions=[question("example.com")], **kwargs))

    def test_positive_uses_the_smallest_ttl(self):
        msg = self.parse(answers=[rr(POINTER_TO_QNAME, A, 300, bytes(4)), rr(POINTER_TO_QNAME, A, 60, bytes(4))])
        self.assertEqual(dnslite.cache_ttl(msg), 60)

    def test_positive_is_capped(self):
        msg = self.parse(answers=[rr(POINTER_TO_QNAME, A, 10**6, bytes(4))])
        self.assertEqual(dnslite.cache_ttl(msg, max_ttl=3600), 3600)

    def test_negative_uses_the_smaller_of_soa_ttl_and_minimum(self):
        short_min = self.parse(authority=[rr(wire("example.com"), SOA, 900, soa_rdata(minimum=120))])
        short_ttl = self.parse(authority=[rr(wire("example.com"), SOA, 60, soa_rdata(minimum=600))])
        self.assertEqual(dnslite.cache_ttl(short_min), 120)
        self.assertEqual(dnslite.cache_ttl(short_ttl), 60)

    def test_nxdomain_without_soa_is_not_cached(self):
        self.assertEqual(dnslite.cache_ttl(self.parse(flags=0x8183)), 0)

    def test_servfail_is_not_cached(self):
        msg = self.parse(flags=0x8182, authority=[rr(wire("example.com"), SOA, 900, soa_rdata())])
        self.assertEqual(dnslite.cache_ttl(msg), 0)


class FakeDns:
    def __init__(self):
        self.zone = {}
        self.udp_queries = 0
        self.tcp_queries = 0
        self.drop_first = 0
        self.spoof_first = False
        self.stopping = False
        self.udp = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.udp.bind(("127.0.0.1", 0))
        self.udp.settimeout(0.02)
        self.address = self.udp.getsockname()
        self.tcp = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.tcp.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.tcp.bind(self.address)
        self.tcp.listen(5)
        self.tcp.settimeout(0.02)
        self.threads = [threading.Thread(target=self.run_udp), threading.Thread(target=self.run_tcp)]
        for t in self.threads:
            t.start()

    def reply(self, query, truncate_ok):
        qid = struct.unpack_from("!H", query)[0]
        pos = 12
        labels = []
        while query[pos]:
            labels.append(query[pos + 1:pos + 1 + query[pos]].decode())
            pos += 1 + query[pos]
        qtype = struct.unpack_from("!H", query, pos + 1)[0]
        qsection = query[12:pos + 5]
        entry = self.zone.get((".".join(labels).lower(), qtype), {"rcode": 3, "answers": [], "authority": []})
        answers = [rr(POINTER_TO_QNAME, qtype, ttl, rdata) for ttl, rdata in entry["answers"]]
        authority = entry["authority"]
        flags = 0x8180 | entry["rcode"]
        if entry.get("truncate") and truncate_ok:
            return struct.pack("!HHHHHH", qid, flags | 0x0200, 1, 0, 0, 0) + qsection
        return struct.pack("!HHHHHH", qid, flags, 1, len(answers), len(authority), 0) + qsection + b"".join(answers) + b"".join(authority)

    def run_udp(self):
        while not self.stopping:
            try:
                query, peer = self.udp.recvfrom(65535)
            except TimeoutError:
                continue
            self.udp_queries += 1
            if self.udp_queries <= self.drop_first:
                continue
            reply = self.reply(query, True)
            if self.spoof_first and self.udp_queries == 1:
                forged = struct.pack("!H", (struct.unpack_from("!H", reply)[0] + 1) & 0xFFFF) + reply[2:]
                self.udp.sendto(forged, peer)
            self.udp.sendto(reply, peer)

    def run_tcp(self):
        while not self.stopping:
            try:
                conn, _ = self.tcp.accept()
            except TimeoutError:
                continue
            with conn:
                conn.settimeout(1)
                try:
                    (length,) = struct.unpack("!H", conn.recv(2))
                    query = conn.recv(length)
                except (OSError, struct.error):
                    continue
                self.tcp_queries += 1
                reply = self.reply(query, False)
                conn.sendall(struct.pack("!H", len(reply)) + reply)

    def close(self):
        self.stopping = True
        for t in self.threads:
            t.join(2)
        self.udp.close()
        self.tcp.close()


def make_fake():
    for _ in range(20):
        try:
            return FakeDns()
        except OSError:
            continue
    raise RuntimeError("no free port pair")


class Clock:
    def __init__(self):
        self.now = 1000.0

    def __call__(self):
        return self.now


class ResolverCase(unittest.TestCase):
    def setUp(self):
        self.fake = make_fake()
        self.addCleanup(self.fake.close)
        self.clock = Clock()
        self.fake.zone[("example.com", A)] = {"rcode": 0, "answers": [(300, bytes([93, 184, 216, 34]))], "authority": []}
        self.fake.zone[("gone.example.com", A)] = {
            "rcode": 3, "answers": [], "authority": [rr(wire("example.com"), SOA, 900, soa_rdata(minimum=120))]}
        self.fake.zone[("empty.example.com", AAAA)] = {
            "rcode": 0, "answers": [], "authority": [rr(wire("example.com"), SOA, 900, soa_rdata(minimum=60))]}
        self.resolver = dnslite.StubResolver(self.fake.address, timeout=0.1, retries=2, clock=self.clock)


class Resolve(ResolverCase):
    def test_resolves_an_address(self):
        answer = self.resolver.resolve("example.com", A)
        self.assertEqual(answer.rcode, 0)
        self.assertEqual([r.rdata for r in answer.records], ["93.184.216.34"])
        self.assertFalse(answer.cached)

    def test_second_call_comes_from_the_cache(self):
        self.resolver.resolve("example.com", A)
        answer = self.resolver.resolve("example.com", A)
        self.assertTrue(answer.cached)
        self.assertEqual(self.fake.udp_queries, 1)

    def test_cache_key_ignores_case_and_trailing_dot(self):
        self.resolver.resolve("Example.COM.", A)
        self.assertTrue(self.resolver.resolve("example.com", A).cached)

    def test_cached_ttl_counts_down(self):
        self.resolver.resolve("example.com", A)
        self.clock.now += 100
        answer = self.resolver.resolve("example.com", A)
        self.assertEqual(answer.records[0].ttl, 200)

    def test_entry_expires_after_its_ttl(self):
        self.resolver.resolve("example.com", A)
        self.clock.now += 299
        self.assertTrue(self.resolver.resolve("example.com", A).cached)
        self.clock.now += 2
        self.assertFalse(self.resolver.resolve("example.com", A).cached)
        self.assertEqual(self.fake.udp_queries, 2)

    def test_types_are_cached_separately(self):
        self.resolver.resolve("example.com", A)
        self.assertFalse(self.resolver.resolve("example.com", AAAA).cached)

    def test_nxdomain_is_cached_for_the_soa_time(self):
        first = self.resolver.resolve("gone.example.com", A)
        self.assertEqual((first.rcode, first.records), (3, []))
        self.clock.now += 100
        self.assertTrue(self.resolver.resolve("gone.example.com", A).cached)
        self.clock.now += 21
        self.assertFalse(self.resolver.resolve("gone.example.com", A).cached)

    def test_nodata_is_cached_too(self):
        first = self.resolver.resolve("empty.example.com", AAAA)
        self.assertEqual((first.rcode, first.records), (0, []))
        self.assertTrue(self.resolver.resolve("empty.example.com", AAAA).cached)
        self.assertEqual(self.fake.udp_queries, 1)

    def test_failure_without_soa_is_not_cached(self):
        self.fake.zone[("bad.example.com", A)] = {"rcode": 2, "answers": [], "authority": []}
        self.assertEqual(self.resolver.resolve("bad.example.com", A).rcode, 2)
        self.assertFalse(self.resolver.resolve("bad.example.com", A).cached)
        self.assertEqual(self.fake.udp_queries, 2)

    def test_ttl_cap(self):
        resolver = dnslite.StubResolver(self.fake.address, timeout=0.1, clock=self.clock, max_ttl=50)
        resolver.resolve("example.com", A)
        self.clock.now += 51
        self.assertFalse(resolver.resolve("example.com", A).cached)

    def test_zero_ttl_is_not_cached(self):
        self.fake.zone[("zero.example.com", A)] = {"rcode": 0, "answers": [(0, bytes(4))], "authority": []}
        self.resolver.resolve("zero.example.com", A)
        self.assertFalse(self.resolver.resolve("zero.example.com", A).cached)


class Transport(ResolverCase):
    def test_retry_after_a_lost_datagram(self):
        self.fake.drop_first = 1
        answer = self.resolver.resolve("example.com", A)
        self.assertEqual(answer.records[0].rdata, "93.184.216.34")
        self.assertEqual(self.fake.udp_queries, 2)

    def test_timeout_after_all_attempts(self):
        self.fake.drop_first = 100
        with self.assertRaises(TimeoutError):
            self.resolver.resolve("example.com", A)
        self.assertEqual(self.fake.udp_queries, 3)

    def test_answer_with_a_wrong_id_is_ignored(self):
        self.fake.spoof_first = True
        answer = self.resolver.resolve("example.com", A)
        self.assertEqual(answer.records[0].rdata, "93.184.216.34")
        self.assertEqual(self.fake.udp_queries, 1)

    def test_truncated_udp_answer_falls_back_to_tcp(self):
        self.fake.zone[("big.example.com", A)] = {
            "rcode": 0, "answers": [(60, bytes([10, 0, 0, i])) for i in range(1, 4)], "authority": [], "truncate": True}
        answer = self.resolver.resolve("big.example.com", A)
        self.assertEqual([r.rdata for r in answer.records], ["10.0.0.1", "10.0.0.2", "10.0.0.3"])
        self.assertEqual((self.fake.udp_queries, self.fake.tcp_queries), (1, 1))


if __name__ == "__main__":
    unittest.main()
