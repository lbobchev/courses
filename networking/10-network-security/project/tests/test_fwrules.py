import contextlib
import io
import ipaddress
import os
import unittest

import fwrules
from fwrules import Decision, Packet, RuleError, Shadow, decide, find_shadowed, parse_packet, parse_rules

HERE = os.path.dirname(os.path.abspath(__file__))


def fixture(name):
    with open(os.path.join(HERE, "fixtures", name)) as handle:
        return handle.read()


def pkt(text):
    return parse_packet(text)


class ParseTests(unittest.TestCase):
    def test_default_policy(self):
        self.assertEqual(parse_rules("default allow").default, "allow")

    def test_default_is_deny_when_missing(self):
        self.assertEqual(parse_rules("allow tcp any any 80").default, "deny")

    def test_comments_and_blank_lines(self):
        ruleset = parse_rules("# note\n\nallow tcp any any 80  # web\n")
        self.assertEqual(len(ruleset.rules), 1)
        self.assertEqual(ruleset.rules[0].lineno, 3)

    def test_fields(self):
        rule = parse_rules("deny udp 10.0.0.0/8 192.0.2.1/32 1000-2000").rules[0]
        self.assertEqual(rule.action, "deny")
        self.assertEqual(rule.proto, "udp")
        self.assertEqual(rule.src, ipaddress.ip_network("10.0.0.0/8"))
        self.assertEqual(rule.dst, ipaddress.ip_network("192.0.2.1/32"))
        self.assertEqual(rule.ports, (1000, 2000))

    def test_single_port_and_any(self):
        rules = parse_rules("allow tcp any any 22\nallow tcp any any any").rules
        self.assertEqual(rules[0].ports, (22, 22))
        self.assertIsNone(rules[1].ports)
        self.assertIsNone(rules[0].src)

    def test_ipv6_network(self):
        rule = parse_rules("allow tcp 2001:db8::/32 any 443").rules[0]
        self.assertEqual(rule.src, ipaddress.ip_network("2001:db8::/32"))

    def test_errors_carry_the_line_number(self):
        bad = [
            ("frobnicate tcp any any 80", "unknown action"),
            ("allow sctp any any 80", "unknown protocol"),
            ("allow tcp any any", "use:"),
            ("allow tcp 10.0.0.1/8 any 80", "bad network"),
            ("allow tcp any any 80-70", "port"),
            ("allow tcp any any 70000", "port"),
            ("allow tcp any any http", "port"),
            ("allow icmp any any 80", "ports need"),
            ("default maybe", "default"),
            ("default deny\ndefault allow", "twice"),
        ]
        for text, fragment in bad:
            with self.subTest(text=text):
                with self.assertRaises(RuleError) as caught:
                    parse_rules("# first\n" + text if "\n" not in text else text)
                self.assertIn(fragment, str(caught.exception))
                self.assertGreaterEqual(caught.exception.lineno, 1)

    def test_error_line_number_value(self):
        with self.assertRaises(RuleError) as caught:
            parse_rules("default deny\n\nallow tcp any any 99999")
        self.assertEqual(caught.exception.lineno, 3)


class DecideTests(unittest.TestCase):
    def setUp(self):
        self.ruleset = parse_rules(fixture("web.rules"))

    def test_first_match_wins(self):
        self.assertEqual(decide(self.ruleset, pkt("tcp 203.0.113.9 192.0.2.10 443")), Decision("allow", 1))

    def test_default_policy_applies(self):
        self.assertEqual(decide(self.ruleset, pkt("tcp 203.0.113.9 192.0.2.10 25")), Decision("deny", None))

    def test_ssh_only_from_one_network(self):
        self.assertEqual(decide(self.ruleset, pkt("tcp 198.51.100.7 192.0.2.10 22")).action, "allow")
        self.assertEqual(decide(self.ruleset, pkt("tcp 203.0.113.7 192.0.2.10 22")).action, "deny")

    def test_port_range_edges(self):
        for port, expected in ((79, "deny"), (80, "allow"), (443, "allow"), (444, "deny")):
            with self.subTest(port=port):
                self.assertEqual(decide(self.ruleset, pkt(f"tcp 203.0.113.9 192.0.2.10 {port}")).action, expected)

    def test_protocol_must_match(self):
        self.assertEqual(decide(self.ruleset, pkt("udp 203.0.113.9 192.0.2.10 443")).action, "deny")

    def test_icmp_has_no_port(self):
        self.assertEqual(decide(self.ruleset, pkt("icmp 203.0.113.9 192.0.2.10")), Decision("allow", 3))

    def test_port_rule_does_not_match_icmp(self):
        ruleset = parse_rules("allow tcp any any 1-65535\ndefault deny")
        self.assertEqual(decide(ruleset, pkt("icmp 192.0.2.1 192.0.2.2")).action, "deny")

    def test_ipv6_rule_ignores_ipv4_packet(self):
        self.assertEqual(decide(self.ruleset, pkt("tcp 2001:db8:5::1 2001:db8:1::10 443")).action, "allow")
        self.assertEqual(decide(self.ruleset, pkt("tcp 2001:db8:5::1 2001:db8:1::11 443")).action, "deny")
        ruleset = parse_rules("allow tcp 2001:db8::/32 any 443")
        self.assertEqual(decide(ruleset, pkt("tcp 192.0.2.1 192.0.2.2 443")).action, "deny")

    def test_any_matches_both_families(self):
        ruleset = parse_rules("allow any any any any")
        self.assertEqual(decide(ruleset, pkt("tcp 192.0.2.1 192.0.2.2 1")).action, "allow")
        self.assertEqual(decide(ruleset, pkt("udp 2001:db8::1 2001:db8::2 1")).action, "allow")

    def test_order_changes_the_result(self):
        allow_first = parse_rules("allow tcp any any 22\ndeny tcp any any 22")
        deny_first = parse_rules("deny tcp any any 22\nallow tcp any any 22")
        packet = pkt("tcp 192.0.2.1 192.0.2.2 22")
        self.assertEqual(decide(allow_first, packet).action, "allow")
        self.assertEqual(decide(deny_first, packet).action, "deny")

    def test_default_allow(self):
        ruleset = parse_rules("default allow\ndeny tcp any any 23")
        self.assertEqual(decide(ruleset, pkt("tcp 192.0.2.1 192.0.2.2 23")).action, "deny")
        self.assertEqual(decide(ruleset, pkt("tcp 192.0.2.1 192.0.2.2 24")), Decision("allow", None))

    def test_empty_ruleset_denies(self):
        self.assertEqual(decide(parse_rules(""), pkt("tcp 192.0.2.1 192.0.2.2 80")), Decision("deny", None))


class ShadowTests(unittest.TestCase):
    def test_example_file(self):
        found = find_shadowed(parse_rules(fixture("shadowed.rules")))
        self.assertEqual(found, [
            Shadow(1, 0, "conflict"),
            Shadow(2, 0, "redundant"),
            Shadow(5, 4, "conflict"),
        ])

    def test_clean_file_has_no_shadow(self):
        self.assertEqual(find_shadowed(parse_rules(fixture("web.rules"))), [])

    def test_later_broader_rule_is_not_shadowed(self):
        ruleset = parse_rules("allow tcp 10.1.0.0/16 any 80\nallow tcp 10.0.0.0/8 any 80")
        self.assertEqual(find_shadowed(ruleset), [])

    def test_wider_ports_are_not_covered_by_narrow_ports(self):
        ruleset = parse_rules("allow tcp any any 80\nallow tcp any any 80-90")
        self.assertEqual(find_shadowed(ruleset), [])

    def test_any_port_covers_a_port(self):
        ruleset = parse_rules("deny tcp any any any\nallow tcp any any 22")
        self.assertEqual(find_shadowed(ruleset), [Shadow(1, 0, "conflict")])

    def test_protocol_any_covers_tcp(self):
        ruleset = parse_rules("deny any any any any\nallow tcp any any 22")
        self.assertEqual(find_shadowed(ruleset), [Shadow(1, 0, "conflict")])

    def test_tcp_does_not_cover_udp(self):
        ruleset = parse_rules("allow tcp any any 53\nallow udp any any 53")
        self.assertEqual(find_shadowed(ruleset), [])

    def test_address_families_do_not_cover_each_other(self):
        ruleset = parse_rules("allow tcp ::/0 any 80\nallow tcp 10.0.0.0/8 any 80")
        self.assertEqual(find_shadowed(ruleset), [])

    def test_reports_the_first_covering_rule_only(self):
        ruleset = parse_rules("allow tcp any any any\nallow tcp any any 80\nallow tcp any any 81")
        self.assertEqual(find_shadowed(ruleset), [Shadow(1, 0, "redundant"), Shadow(2, 0, "redundant")])


class CliTests(unittest.TestCase):
    def run_cli(self, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            code = fwrules.main(list(args))
        return code, out.getvalue()

    def test_packet_decision(self):
        path = os.path.join(HERE, "fixtures", "web.rules")
        code, text = self.run_cli(path, "--packet", "tcp 203.0.113.9 192.0.2.10 443")
        self.assertEqual((code, text.strip()), (0, "allow (rule 2)"))
        code, text = self.run_cli(path, "--packet", "tcp 203.0.113.9 192.0.2.10 25")
        self.assertEqual((code, text.strip()), (1, "deny (default policy)"))

    def test_lint_output(self):
        path = os.path.join(HERE, "fixtures", "shadowed.rules")
        code, text = self.run_cli(path)
        self.assertEqual(code, 1)
        self.assertIn("rule 2 is shadowed by rule 1 (conflict)", text)

    def test_lint_clean_file(self):
        code, text = self.run_cli(os.path.join(HERE, "fixtures", "web.rules"))
        self.assertEqual((code, text), (0, ""))


if __name__ == "__main__":
    unittest.main()
