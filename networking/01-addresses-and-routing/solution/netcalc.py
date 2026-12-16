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


def _parse_v4(text):
    parts = text.split(".")
    if len(parts) != 4:
        raise ValueError(f"bad IPv4 address: {text!r}")
    value = 0
    for part in parts:
        if not (part.isascii() and part.isdigit()) or len(part) > 3:
            raise ValueError(f"bad IPv4 octet: {part!r}")
        if len(part) > 1 and part[0] == "0":
            raise ValueError(f"leading zero in octet: {part!r}")
        octet = int(part)
        if octet > 255:
            raise ValueError(f"octet out of range: {part!r}")
        value = (value << 8) | octet
    return value


def _parse_group(group):
    if not 1 <= len(group) <= 4 or any(c not in "0123456789abcdefABCDEF" for c in group):
        raise ValueError(f"bad IPv6 group: {group!r}")
    return int(group, 16)


def _parse_v6(text):
    if text.count("::") > 1:
        raise ValueError(f"more than one '::' in {text!r}")
    if "::" in text:
        head_text, tail_text = text.split("::")
        head = head_text.split(":") if head_text else []
        tail = tail_text.split(":") if tail_text else []
        if len(head) + len(tail) > 7:
            raise ValueError(f"too many groups in {text!r}")
        groups = [_parse_group(g) for g in head]
        groups += [0] * (8 - len(head) - len(tail))
        groups += [_parse_group(g) for g in tail]
    else:
        parts = text.split(":")
        if len(parts) != 8:
            raise ValueError(f"need 8 groups in {text!r}")
        groups = [_parse_group(g) for g in parts]
    value = 0
    for group in groups:
        value = (value << 16) | group
    return value


def parse_address(text):
    if ":" in text:
        return 6, _parse_v6(text)
    return 4, _parse_v4(text)


def format_address(version, value):
    if version == 4:
        return ".".join(str((value >> shift) & 0xFF) for shift in (24, 16, 8, 0))
    groups = [(value >> shift) & 0xFFFF for shift in range(112, -16, -16)]
    best_start, best_len = -1, 0
    i = 0
    while i < 8:
        if groups[i] == 0:
            j = i
            while j < 8 and groups[j] == 0:
                j += 1
            if j - i > best_len:
                best_start, best_len = i, j - i
            i = j
        else:
            i += 1
    if best_len < 2:
        return ":".join(f"{g:x}" for g in groups)
    head = ":".join(f"{g:x}" for g in groups[:best_start])
    tail = ":".join(f"{g:x}" for g in groups[best_start + best_len:])
    return f"{head}::{tail}"


def parse_cidr(text, strict=True):
    address_text, sep, prefix_text = text.partition("/")
    if not sep or not (prefix_text.isascii() and prefix_text.isdigit()):
        raise ValueError(f"bad CIDR: {text!r}")
    version, value = parse_address(address_text)
    prefix = int(prefix_text)
    bits = BITS[version]
    if prefix > bits:
        raise ValueError(f"prefix too long: {prefix}")
    host_bits = bits - prefix
    if value & ((1 << host_bits) - 1):
        if strict:
            raise ValueError(f"host bits set in {text!r}")
        value &= ~((1 << host_bits) - 1)
    return Network(version, value, prefix)


def netmask(net):
    bits = BITS[net.version]
    return ((1 << bits) - 1) ^ ((1 << (bits - net.prefix)) - 1)


def num_addresses(net):
    return 1 << (BITS[net.version] - net.prefix)


def last_address(net):
    return net.address + num_addresses(net) - 1


def host_range(net):
    first, last = net.address, last_address(net)
    if net.version == 4 and net.prefix <= 30:
        return first + 1, last - 1
    return first, last


def contains(net, address_text):
    version, value = parse_address(address_text)
    if version != net.version:
        return False
    shift = BITS[version] - net.prefix
    return (value >> shift) == (net.address >> shift)


def subnets(net, new_prefix):
    if not net.prefix <= new_prefix <= BITS[net.version]:
        raise ValueError(f"bad prefix length: {new_prefix}")
    step = 1 << (BITS[net.version] - new_prefix)
    count = 1 << (new_prefix - net.prefix)
    return [Network(net.version, net.address + i * step, new_prefix) for i in range(count)]


def lookup(routes, destination):
    best = None
    best_prefix = -1
    for cidr, next_hop in routes:
        net = parse_cidr(cidr)
        if net.prefix > best_prefix and contains(net, destination):
            best, best_prefix = next_hop, net.prefix
    return best


def classify(address_text):
    version, _ = parse_address(address_text)
    name = lookup(SPECIAL_BLOCKS, address_text)
    if name is not None:
        return name
    return "public" if version == 4 else "global-unicast"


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
