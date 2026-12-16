import sys
from dataclasses import dataclass

BITS = {4: 32, 6: 128}

SPECIAL_BLOCKS = [
    ("0.0.0.0/8", "this-network"),
    ("10.0.0.0/8", "private"),
    ("100.64.0.0/10", "shared-address-space"),
    ("127.0.0.0/8", "loopback"),
    ("169.254.0.0/16", "link-local"),
    ("172.16.0.0/12", "private"),
    ("192.0.0.0/24", "ietf-protocol"),
    ("192.0.2.0/24", "documentation"),
    ("192.168.0.0/16", "private"),
    ("198.18.0.0/15", "benchmarking"),
    ("198.51.100.0/24", "documentation"),
    ("203.0.113.0/24", "documentation"),
    ("224.0.0.0/4", "multicast"),
    ("240.0.0.0/4", "reserved"),
    ("255.255.255.255/32", "broadcast"),
    ("::/128", "unspecified"),
    ("::1/128", "loopback"),
    ("::ffff:0:0/96", "ipv4-mapped"),
    ("64:ff9b::/96", "nat64"),
    ("2001:db8::/32", "documentation"),
    ("3fff::/20", "documentation"),
    ("fc00::/7", "unique-local"),
    ("fe80::/10", "link-local"),
    ("ff00::/8", "multicast"),
]


@dataclass(frozen=True)
class Network:
    version: int
    address: int
    prefix: int

    def __str__(self):
        return f"{format_address(self.version, self.address)}/{self.prefix}"


def parse_address(text):
    # TODO(1): return (4, value) for an IPv4 address and (6, value) for an IPv6 address.
    # IPv4: four decimal octets, 0-255, no leading zeros. IPv6: eight 16-bit groups, one "::" at most.
    # Raise ValueError for bad text. Do not use the ipaddress module.
    return None


def format_address(version, value):
    # TODO(2): IPv4 as dotted decimal. IPv6 in the RFC 5952 form: lower case, no leading zeros,
    # the longest run of two or more zero groups becomes "::" (the first run wins a tie).
    return ""


def parse_cidr(text, strict=True):
    # TODO(3): parse "address/prefix" into a Network. Raise ValueError for a missing or bad prefix.
    # If strict is true, raise ValueError when host bits are set. If false, clear the host bits.
    return None


def netmask(net):
    # TODO(4): the netmask as an integer.
    return -1


def num_addresses(net):
    # TODO(4): the number of addresses in the network.
    return -1


def last_address(net):
    # TODO(4): the last address (the broadcast address in IPv4) as an integer.
    return -1


def host_range(net):
    # TODO(4): (first, last) usable host addresses as integers.
    # IPv4 /30 and shorter: skip the network and broadcast addresses. /31 and /32: use all addresses (RFC 3021).
    return (-1, -1)


def contains(net, address_text):
    # TODO(5): true if the address is in the network. Use shifts and compares. A different IP version gives False.
    return None


def subnets(net, new_prefix):
    # TODO(6): split the network into subnets of length new_prefix, in address order.
    # Raise ValueError when new_prefix is shorter than net.prefix or longer than the address size.
    return None


def lookup(routes, destination):
    # TODO(7): routes is a list of (cidr_text, next_hop). Return the next hop of the matching route
    # with the longest prefix, or None. The order of the list must not matter.
    return None


def classify(address_text):
    # TODO(8): return the name of the most specific block in SPECIAL_BLOCKS that holds the address.
    # No match: "public" for IPv4 and "global-unicast" for IPv6.
    return ""


def main(argv):
    if len(argv) != 2:
        print("usage: python3 netcalc.py ADDRESS/PREFIX")
        return 2
    net = parse_cidr(argv[1], strict=False)
    first, last = host_range(net)
    print(f"network   {net}")
    print(f"netmask   {format_address(net.version, netmask(net))}")
    print(f"last      {format_address(net.version, last_address(net))}")
    print(f"hosts     {format_address(net.version, first)} - {format_address(net.version, last)}")
    print(f"size      {num_addresses(net)}")
    print(f"class     {classify(format_address(net.version, net.address))}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
