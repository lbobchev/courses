import ipaddress
import sys
from dataclasses import dataclass

PROTOCOLS = ("tcp", "udp", "icmp", "any")
ACTIONS = ("allow", "deny")


class RuleError(Exception):
    def __init__(self, lineno, message):
        super().__init__(f"line {lineno}: {message}")
        self.lineno = lineno
        self.message = message


@dataclass(frozen=True)
class Packet:
    proto: str
    src: object
    dst: object
    dport: int | None = None


@dataclass(frozen=True)
class Rule:
    action: str
    proto: str
    src: object
    dst: object
    ports: tuple | None
    lineno: int


@dataclass(frozen=True)
class RuleSet:
    default: str
    rules: tuple


@dataclass(frozen=True)
class Decision:
    action: str
    rule_index: int | None


@dataclass(frozen=True)
class Shadow:
    index: int
    by: int
    kind: str


def parse_network(text, lineno):
    if text == "any":
        return None
    try:
        return ipaddress.ip_network(text, strict=True)
    except ValueError as exc:
        raise RuleError(lineno, f"bad network {text!r}: {exc}") from None


def parse_ports(text, lineno):
    # TODO(1): "any" gives None. "80" gives (80, 80). "1000-2000" gives (1000, 2000).
    # Raise RuleError(lineno, ...) for text that is not digits, a range with low > high, or a port above 65535.
    raise NotImplementedError("TODO(1)")


def parse_rules(text):
    # TODO(2): one rule or "default allow|deny" for each line. "#" starts a comment. Skip blank lines.
    # Rule line: <action> <proto> <src> <dst> <ports>. Use parse_network and parse_ports.
    # The default policy is "deny" when the file has no default line.
    # Raise RuleError(lineno, message) for: an unknown action or protocol, a wrong word count,
    # a second default line, or ports on a protocol that is not tcp or udp.
    raise NotImplementedError("TODO(2)")


def parse_packet(text):
    words = text.split()
    if len(words) not in (3, 4):
        raise ValueError("use: <proto> <src> <dst> [dport]")
    proto = words[0]
    dport = int(words[3]) if len(words) == 4 else None
    return Packet(proto, ipaddress.ip_address(words[1]), ipaddress.ip_address(words[2]), dport)


def address_matches(network, address):
    if network is None:
        return True
    return address.version == network.version and address in network


def rule_matches(rule, packet):
    # TODO(3): True when protocol, source, destination, and destination port all match.
    # A rule with ports never matches a packet without a port (icmp). Use address_matches.
    raise NotImplementedError("TODO(3)")


def decide(ruleset, packet):
    # TODO(4): the first matching rule wins. Return Decision(rule.action, index).
    # When no rule matches, return Decision(ruleset.default, None).
    raise NotImplementedError("TODO(4)")


def network_covers(outer, inner):
    if outer is None:
        return True
    if inner is None:
        return False
    return inner.version == outer.version and inner.subnet_of(outer)


def ports_cover(outer, inner):
    # TODO(5): True when every port of inner is also in outer. None means any port.
    raise NotImplementedError("TODO(5)")


def rule_covers(outer, inner):
    # TODO(5): True when outer matches every packet that inner matches
    # (protocol, source, destination, and ports). Use network_covers and ports_cover.
    raise NotImplementedError("TODO(5)")


def find_shadowed(ruleset):
    # TODO(6): for each rule, find the first earlier rule that covers it.
    # Return Shadow(index, by, kind) in rule order. kind is "redundant" when both actions
    # are equal, and "conflict" when they differ. The indexes start at 0.
    raise NotImplementedError("TODO(6)")


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if not argv:
        print("usage: fwrules.py RULEFILE [--packet 'tcp SRC DST PORT']", file=sys.stderr)
        return 2
    with open(argv[0]) as handle:
        try:
            ruleset = parse_rules(handle.read())
        except RuleError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2
    if "--packet" in argv:
        packet = parse_packet(argv[argv.index("--packet") + 1])
        decision = decide(ruleset, packet)
        where = "default policy" if decision.rule_index is None else f"rule {decision.rule_index + 1}"
        print(f"{decision.action} ({where})")
        return 0 if decision.action == "allow" else 1
    shadows = find_shadowed(ruleset)
    for item in shadows:
        print(f"rule {item.index + 1} is shadowed by rule {item.by + 1} ({item.kind})")
    return 1 if shadows else 0


if __name__ == "__main__":
    sys.exit(main())
