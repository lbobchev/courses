import ipaddress
import unittest

import netcalc


class ParseAddress(unittest.TestCase):
    def test_ipv4_matches_ipaddress(self):
        for text in ["0.0.0.0", "127.0.0.1", "192.168.10.200", "255.255.255.255"]:
            self.assertEqual(netcalc.parse_address(text), (4, int(ipaddress.IPv4Address(text))))

    def test_ipv4_rejects_bad_text(self):
        for text in ["1.2.3", "1.2.3.4.5", "256.1.1.1", "01.2.3.4", "1.2.3.-4", "a.b.c.d", "1..2.3", ""]:
            with self.assertRaises(ValueError, msg=text):
                netcalc.parse_address(text)

    def test_ipv6_matches_ipaddress(self):
        for text in ["::", "::1", "2001:db8::1", "fe80::1:2", "1:2:3:4:5:6:7:8", "1:2:3:4:5:6:7::", "::2:3:4:5:6:7:8",
                     "2001:0DB8:0:0:8:800:200C:417A"]:
            self.assertEqual(netcalc.parse_address(text), (6, int(ipaddress.IPv6Address(text))), text)

    def test_ipv6_rejects_bad_text(self):
        for text in ["1::2::3", ":::", "1:2:3:4:5:6:7", "1:2:3:4:5:6:7:8:9", "12345::", "g::1", ":1::", "1:2:3:4:5:6:7:8::"]:
            with self.assertRaises(ValueError, msg=text):
                netcalc.parse_address(text)


class FormatAddress(unittest.TestCase):
    def test_ipv4_round_trip(self):
        for text in ["0.0.0.0", "10.1.2.3", "255.255.255.255"]:
            self.assertEqual(netcalc.format_address(*netcalc.parse_address(text)), text)

    def test_ipv6_is_compressed_like_rfc5952(self):
        for text in ["::", "::1", "2001:db8::1", "2001:db8:0:0:1:0:0:1", "1:0:0:2:0:0:0:3", "1:0:2:3:4:5:6:7", "fe80::"]:
            expected = str(ipaddress.IPv6Address(text))
            version, value = netcalc.parse_address(text)
            self.assertEqual(netcalc.format_address(version, value), expected, text)

    def test_ipv6_single_zero_group_is_not_compressed(self):
        self.assertEqual(netcalc.format_address(*netcalc.parse_address("2001:db8:0:1:1:1:1:1")), "2001:db8:0:1:1:1:1:1")


class ParseCidr(unittest.TestCase):
    def test_valid_networks(self):
        for text in ["10.0.0.0/8", "192.168.1.0/24", "0.0.0.0/0", "1.2.3.4/32", "2001:db8::/32", "::/0", "fe80::/10"]:
            net = netcalc.parse_cidr(text)
            self.assertEqual(str(net), str(ipaddress.ip_network(text)))

    def test_strict_rejects_host_bits(self):
        with self.assertRaises(ValueError):
            netcalc.parse_cidr("192.168.1.5/24")

    def test_non_strict_clears_host_bits(self):
        self.assertEqual(str(netcalc.parse_cidr("192.168.1.5/24", strict=False)), "192.168.1.0/24")

    def test_rejects_bad_prefix(self):
        for text in ["10.0.0.0", "10.0.0.0/33", "10.0.0.0/-1", "10.0.0.0/x", "::/129", "10.0.0.0/"]:
            with self.assertRaises(ValueError, msg=text):
                netcalc.parse_cidr(text)


class NetworkFacts(unittest.TestCase):
    NETS = ["10.0.0.0/8", "192.168.1.0/24", "192.168.1.128/25", "203.0.113.4/30", "203.0.113.4/31", "203.0.113.4/32",
            "0.0.0.0/0"]

    def test_netmask(self):
        for text in self.NETS:
            ref = ipaddress.ip_network(text)
            self.assertEqual(netcalc.netmask(netcalc.parse_cidr(text)), int(ref.netmask), text)

    def test_last_address_is_broadcast(self):
        for text in self.NETS:
            ref = ipaddress.ip_network(text)
            self.assertEqual(netcalc.last_address(netcalc.parse_cidr(text)), int(ref.broadcast_address), text)

    def test_num_addresses(self):
        for text in self.NETS + ["2001:db8::/48", "::/0"]:
            ref = ipaddress.ip_network(text)
            self.assertEqual(netcalc.num_addresses(netcalc.parse_cidr(text)), ref.num_addresses, text)

    def test_host_range_ipv4(self):
        for text in self.NETS:
            ref = ipaddress.ip_network(text)
            first = next(iter(ref.hosts()))
            last = ref[-1] if ref.prefixlen >= 31 else ref[-2]
            self.assertEqual(netcalc.host_range(netcalc.parse_cidr(text)), (int(first), int(last)), text)


class Contains(unittest.TestCase):
    def test_ipv4(self):
        net = netcalc.parse_cidr("192.168.1.0/24")
        self.assertTrue(netcalc.contains(net, "192.168.1.0"))
        self.assertTrue(netcalc.contains(net, "192.168.1.255"))
        self.assertFalse(netcalc.contains(net, "192.168.2.0"))
        self.assertFalse(netcalc.contains(net, "192.168.0.255"))

    def test_ipv6(self):
        net = netcalc.parse_cidr("2001:db8::/32")
        self.assertTrue(netcalc.contains(net, "2001:db8:ffff::1"))
        self.assertFalse(netcalc.contains(net, "2001:db9::1"))

    def test_default_route_contains_everything_of_its_family(self):
        self.assertTrue(netcalc.contains(netcalc.parse_cidr("0.0.0.0/0"), "8.8.8.8"))
        self.assertFalse(netcalc.contains(netcalc.parse_cidr("0.0.0.0/0"), "::1"))

    def test_agrees_with_ipaddress(self):
        net_text = "172.16.0.0/12"
        ref = ipaddress.ip_network(net_text)
        net = netcalc.parse_cidr(net_text)
        for text in ["172.15.255.255", "172.16.0.0", "172.31.255.255", "172.32.0.0", "10.0.0.1"]:
            self.assertEqual(netcalc.contains(net, text), ipaddress.ip_address(text) in ref, text)


class Subnets(unittest.TestCase):
    def test_split_matches_ipaddress(self):
        for text, new_prefix in [("192.168.0.0/24", 26), ("10.0.0.0/8", 10), ("192.168.1.0/24", 24), ("2001:db8::/32", 34),
                                 ("203.0.113.0/30", 32)]:
            ref = [str(n) for n in ipaddress.ip_network(text).subnets(new_prefix=new_prefix)]
            got = [str(n) for n in netcalc.subnets(netcalc.parse_cidr(text), new_prefix)]
            self.assertEqual(got, ref, text)

    def test_rejects_shorter_or_too_long_prefix(self):
        net = netcalc.parse_cidr("192.168.0.0/24")
        for bad in (23, 33):
            with self.assertRaises(ValueError):
                netcalc.subnets(net, bad)


class Lookup(unittest.TestCase):
    ROUTES = [
        ("0.0.0.0/0", "gateway"),
        ("10.0.0.0/8", "vpn"),
        ("10.1.0.0/16", "branch"),
        ("10.1.2.0/24", "lab"),
        ("192.168.1.0/24", "lan"),
        ("2001:db8::/32", "v6-site"),
        ("::/0", "v6-gateway"),
    ]

    def test_longest_prefix_wins(self):
        self.assertEqual(netcalc.lookup(self.ROUTES, "10.1.2.9"), "lab")
        self.assertEqual(netcalc.lookup(self.ROUTES, "10.1.9.9"), "branch")
        self.assertEqual(netcalc.lookup(self.ROUTES, "10.9.9.9"), "vpn")

    def test_default_route(self):
        self.assertEqual(netcalc.lookup(self.ROUTES, "8.8.8.8"), "gateway")

    def test_order_of_the_table_does_not_matter(self):
        self.assertEqual(netcalc.lookup(list(reversed(self.ROUTES)), "10.1.2.9"), "lab")

    def test_no_match_returns_none(self):
        self.assertIsNone(netcalc.lookup([("10.0.0.0/8", "vpn")], "11.0.0.1"))

    def test_families_do_not_mix(self):
        self.assertEqual(netcalc.lookup(self.ROUTES, "2001:db8::5"), "v6-site")
        self.assertEqual(netcalc.lookup(self.ROUTES, "2001:db9::5"), "v6-gateway")
        self.assertIsNone(netcalc.lookup([("0.0.0.0/0", "gateway")], "::1"))

    def test_agrees_with_a_brute_force_search(self):
        dests = ["10.1.2.3", "10.200.0.1", "192.168.1.77", "192.168.2.1", "1.1.1.1"]
        nets = [(ipaddress.ip_network(c), hop) for c, hop in self.ROUTES if ":" not in c]
        for dest in dests:
            addr = ipaddress.ip_address(dest)
            matches = [(n.prefixlen, hop) for n, hop in nets if addr in n]
            self.assertEqual(netcalc.lookup(self.ROUTES, dest), max(matches)[1], dest)


class Classify(unittest.TestCase):
    def test_ipv4_blocks(self):
        cases = {
            "10.20.30.40": "private",
            "172.16.0.1": "private",
            "172.32.0.1": "public",
            "192.168.50.1": "private",
            "100.64.0.1": "shared-address-space",
            "127.0.0.1": "loopback",
            "169.254.10.10": "link-local",
            "192.0.2.55": "documentation",
            "198.51.100.1": "documentation",
            "203.0.113.200": "documentation",
            "224.0.0.251": "multicast",
            "255.255.255.255": "broadcast",
            "8.8.8.8": "public",
        }
        for text, expected in cases.items():
            self.assertEqual(netcalc.classify(text), expected, text)

    def test_ipv6_blocks(self):
        cases = {
            "::1": "loopback",
            "::": "unspecified",
            "fe80::1": "link-local",
            "fd12:3456:789a::1": "unique-local",
            "ff02::1": "multicast",
            "2001:db8::1": "documentation",
            "3fff:0:1::1": "documentation",
            "::ffff:0:1": "ipv4-mapped",
            "64:ff9b::808:808": "nat64",
            "2606:4700::1": "global-unicast",
        }
        for text, expected in cases.items():
            self.assertEqual(netcalc.classify(text), expected, text)

    def test_private_blocks_agree_with_ipaddress_for_rfc1918(self):
        for text in ["10.0.0.1", "172.20.1.1", "192.168.0.1"]:
            self.assertTrue(ipaddress.ip_address(text).is_private)
            self.assertEqual(netcalc.classify(text), "private")


if __name__ == "__main__":
    unittest.main()
