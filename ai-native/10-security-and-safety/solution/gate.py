import fnmatch
import re
from dataclasses import dataclass

DECISIONS = ("allow", "ask", "deny")
SHELL_META = re.compile(r"[;&|`$<>\n]")
RULE_TEXT = re.compile(r"^(?P<tool>[\w.*?-]+)(?:\((?P<args>.*)\))?$")


@dataclass(frozen=True)
class Rule:
    decision: str
    tool: str
    args: tuple[tuple[str, str], ...] = ()

    def matches(self, tool: str, arguments: dict) -> bool:
        if not fnmatch.fnmatchcase(tool, self.tool):
            return False
        for key, pattern in self.args:
            if key not in arguments:
                return False
            value = str(arguments[key])
            if self.decision == "allow" and SHELL_META.search(value):
                return False
            if not fnmatch.fnmatchcase(value, pattern):
                return False
        return True


def parse_rule(decision: str, text: str) -> Rule:
    if decision not in DECISIONS:
        raise ValueError(f"unknown decision: {decision}")
    match = RULE_TEXT.match(text.strip())
    if not match:
        raise ValueError(f"malformed rule: {text}")
    args = []
    if match.group("args"):
        for part in match.group("args").split(";"):
            key, separator, pattern = part.partition("=")
            if not separator or not key.strip():
                raise ValueError(f"malformed argument pattern: {part}")
            args.append((key.strip(), pattern))
    return Rule(decision, match.group("tool"), tuple(args))


class PermissionGate:
    def __init__(self, rules: list[Rule], default: str = "ask"):
        if default not in DECISIONS:
            raise ValueError(f"unknown decision: {default}")
        self.rules = list(rules)
        self.default = default

    def decide(self, tool: str, arguments: dict) -> str:
        matched = {r.decision for r in self.rules if r.matches(tool, arguments)}
        for decision in DECISIONS[::-1]:
            if decision in matched:
                return decision
        return self.default


def _error(tool_use_id: str, message: str) -> dict:
    return {
        "type": "tool_result",
        "tool_use_id": tool_use_id,
        "content": message,
        "is_error": True,
    }


def run_tool_calls(gate, tool_uses, tools: dict, approve) -> list[dict]:
    results = []
    for block in tool_uses:
        decision = gate.decide(block.name, block.input)
        if decision == "deny":
            results.append(_error(block.id, f"Denied by policy: {block.name}"))
            continue
        if decision == "ask" and not approve(block.name, block.input):
            results.append(_error(block.id, f"Not approved by the user: {block.name}"))
            continue
        function = tools.get(block.name)
        if function is None:
            results.append(_error(block.id, f"Unknown tool: {block.name}"))
            continue
        try:
            output = function(**block.input)
        except Exception as error:
            results.append(_error(block.id, f"{type(error).__name__}: {error}"))
            continue
        results.append(
            {"type": "tool_result", "tool_use_id": block.id, "content": str(output)}
        )
    return results
