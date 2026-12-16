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
        # TODO(2): Match the tool name and every argument pattern with fnmatch. An allow rule must refuse values with shell operators (SHELL_META).
        raise NotImplementedError


def parse_rule(decision: str, text: str) -> Rule:
    # TODO(1): Parse 'tool' or 'tool(key=glob;key=glob)'. Raise ValueError for an unknown decision or a malformed rule.
    raise NotImplementedError


class PermissionGate:
    def __init__(self, rules: list[Rule], default: str = "ask"):
        if default not in DECISIONS:
            raise ValueError(f"unknown decision: {default}")
        self.rules = list(rules)
        self.default = default

    def decide(self, tool: str, arguments: dict) -> str:
        # TODO(3): Deny beats ask, ask beats allow. Return self.default when no rule matches.
        raise NotImplementedError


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
