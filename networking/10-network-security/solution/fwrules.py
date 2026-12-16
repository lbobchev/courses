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
    if text == "any":
        return None
    low, sep, high = text.partition("-")
    if not (low.isascii() and low.isdigit() and (not sep or (high.isascii() and high.isdigit()))):
        raise RuleError(lineno, f"bad port range {text!r}")
    first = int(low)
    last = int(high) if sep else first
    if not (0 <= first <= last <= 65535):
        raise RuleError(lineno, f"port out of range {text!r}")
    return (first, last)


def parse_rules(text):
    default = None
    rules = []
    for lineno, raw in enumerate(text.splitlines(), start=1):
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        words = line.split()
        if words[0] == "default":
            if len(words) != 2 or words[1] not in ACTIONS:
                raise RuleError(lineno, "use: default allow|deny")
            if default is not None:
                raise RuleError(lineno, "default policy set twice")
            default = words[1]
            continue
        if words[0] not in ACTIONS:
            raise RuleError(lineno, f"unknown action {words[0]!r}")
        if len(words) != 5:
            raise RuleError(lineno, "use: <action> <proto> <src> <dst> <ports>")
        action, proto, src, dst, ports = words
        if proto not in PROTOCOLS:
            raise RuleError(lineno, f"unknown protocol {proto!r}")
        parsed_ports = parse_ports(ports, lineno)
        if parsed_ports is not None and proto not in ("tcp", "udp"):
            raise RuleError(lineno, f"ports need tcp or udp, not {proto}")
        rules.append(Rule(action, proto, parse_network(src, lineno),
                          parse_network(dst, lineno), parsed_ports, lineno))
    return RuleSet(default or "deny", tuple(rules))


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
    if rule.proto != "any" and rule.proto != packet.proto:
        return False
    if not address_matches(rule.src, packet.src) or not address_matches(rule.dst, packet.dst):
        return False
    if rule.ports is None:
        return True
    return packet.dport is not None and rule.ports[0] <= packet.dport <= rule.ports[1]


def decide(ruleset, packet):
    for index, rule in enumerate(ruleset.rules):
        if rule_matches(rule, packet):
            return Decision(rule.action, index)
    return Decision(ruleset.default, None)


def network_covers(outer, inner):
    if outer is None:
        return True
    if inner is None:
        return False
    return inner.version == outer.version and inner.subnet_of(outer)


def ports_cover(outer, inner):
    if outer is None:
        return True
    if inner is None:
        return False
    return outer[0] <= inner[0] and inner[1] <= outer[1]


def rule_covers(outer, inner):
    return ((outer.proto == "any" or outer.proto == inner.proto)
            and network_covers(outer.src, inner.src)
            and network_covers(outer.dst, inner.dst)
            and ports_cover(outer.ports, inner.ports))


def find_shadowed(ruleset):
    found = []
    for later, rule in enumerate(ruleset.rules):
        for earlier in range(later):
            if rule_covers(ruleset.rules[earlier], rule):
                same = ruleset.rules[earlier].action == rule.action
                found.append(Shadow(later, earlier, "redundant" if same else "conflict"))
                break
    return found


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
