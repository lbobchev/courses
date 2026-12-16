import unittest
from types import SimpleNamespace

from gate import PermissionGate, Rule, parse_rule, run_tool_calls


def call(call_id, name, tool_input):
    return SimpleNamespace(type="tool_use", id=call_id, name=name, input=tool_input)


class ParseRuleTest(unittest.TestCase):
    def test_tool_only(self):
        self.assertEqual(parse_rule("allow", "read_file"), Rule("allow", "read_file", ()))

    def test_with_argument_patterns(self):
        rule = parse_rule("deny", "bash(command=*rm *;cwd=/srv/*)")
        self.assertEqual(rule.args, (("command", "*rm *"), ("cwd", "/srv/*")))

    def test_unknown_decision(self):
        with self.assertRaises(ValueError):
            parse_rule("permit", "read_file")

    def test_malformed_rule(self):
        for text in ("bash(command", "bash(command)", "bash(=x)", ""):
            with self.assertRaises(ValueError, msg=text):
                parse_rule("allow", text)


class MatchTest(unittest.TestCase):
    def test_tool_name_glob(self):
        rule = Rule("allow", "read_*")
        self.assertTrue(rule.matches("read_file", {}))
        self.assertFalse(rule.matches("write_file", {}))

    def test_argument_pattern(self):
        rule = parse_rule("allow", "bash(command=git status*)")
        self.assertTrue(rule.matches("bash", {"command": "git status -s"}))
        self.assertFalse(rule.matches("bash", {"command": "git push"}))

    def test_missing_argument_does_not_match(self):
        rule = parse_rule("deny", "bash(command=*)")
        self.assertFalse(rule.matches("bash", {}))

    def test_allow_rule_rejects_shell_chaining(self):
        rule = parse_rule("allow", "bash(command=git *)")
        for command in ("git status; rm x", "git status && ls", "git log | cat", "git $(id)"):
            self.assertFalse(rule.matches("bash", {"command": command}), command)

    def test_deny_rule_still_matches_chained_text(self):
        rule = parse_rule("deny", "bash(command=*rm *)")
        self.assertTrue(rule.matches("bash", {"command": "git status; rm x"}))


class DecideTest(unittest.TestCase):
    def setUp(self):
        self.gate = PermissionGate(
            [
                parse_rule("allow", "read_file"),
                parse_rule("allow", "bash(command=git *)"),
                parse_rule("ask", "write_file"),
                parse_rule("deny", "bash(command=*rm *)"),
                parse_rule("deny", "read_file(path=*secret*)"),
            ]
        )

    def test_allow(self):
        self.assertEqual(self.gate.decide("read_file", {"path": "a.txt"}), "allow")

    def test_deny_beats_allow(self):
        self.assertEqual(self.gate.decide("read_file", {"path": "my_secret.txt"}), "deny")

    def test_ask(self):
        self.assertEqual(self.gate.decide("write_file", {"path": "a"}), "ask")

    def test_default_is_ask(self):
        self.assertEqual(self.gate.decide("unknown_tool", {}), "ask")

    def test_custom_default(self):
        self.assertEqual(PermissionGate([], default="deny").decide("x", {}), "deny")

    def test_chained_git_command_is_not_allowed(self):
        self.assertEqual(
            self.gate.decide("bash", {"command": "git status; echo hi"}), "ask"
        )

    def test_rm_in_chain_is_denied(self):
        self.assertEqual(
            self.gate.decide("bash", {"command": "git status; rm -rf x"}), "deny"
        )

    def test_invalid_default(self):
        with self.assertRaises(ValueError):
            PermissionGate([], default="maybe")


class RunToolCallsTest(unittest.TestCase):
    def setUp(self):
        self.gate = PermissionGate(
            [
                parse_rule("allow", "echo"),
                parse_rule("allow", "boom"),
                parse_rule("ask", "write"),
                parse_rule("deny", "nuke"),
            ]
        )
        self.tools = {
            "echo": lambda text: text.upper(),
            "boom": lambda: 1 / 0,
            "write": lambda path: f"wrote {path}",
            "nuke": lambda: "never",
        }

    def run_calls(self, calls, approve=lambda n, a: True):
        return run_tool_calls(self.gate, calls, self.tools, approve)

    def test_allowed_call_returns_result(self):
        result = self.run_calls([call("t1", "echo", {"text": "hi"})])
        self.assertEqual(
            result,
            [{"type": "tool_result", "tool_use_id": "t1", "content": "HI"}],
        )

    def test_denied_call_is_an_error_result(self):
        result = self.run_calls([call("t1", "nuke", {})])
        self.assertTrue(result[0]["is_error"])
        self.assertIn("Denied by policy", result[0]["content"])

    def test_ask_calls_the_approver(self):
        seen = []

        def approve(name, arguments):
            seen.append((name, arguments))
            return True

        result = self.run_calls([call("t1", "write", {"path": "a"})], approve)
        self.assertEqual(seen, [("write", {"path": "a"})])
        self.assertEqual(result[0]["content"], "wrote a")

    def test_refused_approval_is_an_error_result(self):
        result = self.run_calls([call("t1", "write", {"path": "a"})], lambda n, a: False)
        self.assertTrue(result[0]["is_error"])
        self.assertIn("Not approved", result[0]["content"])

    def test_tool_exception_becomes_error_result(self):
        result = self.run_calls([call("t1", "boom", {})])
        self.assertTrue(result[0]["is_error"])
        self.assertIn("ZeroDivisionError", result[0]["content"])

    def test_unknown_tool(self):
        gate = PermissionGate([parse_rule("allow", "ghost")])
        result = run_tool_calls(gate, [call("t1", "ghost", {})], {}, lambda n, a: True)
        self.assertIn("Unknown tool", result[0]["content"])

    def test_results_keep_call_order(self):
        result = self.run_calls(
            [call("a", "echo", {"text": "x"}), call("b", "nuke", {}), call("c", "echo", {"text": "y"})]
        )
        self.assertEqual([r["tool_use_id"] for r in result], ["a", "b", "c"])


if __name__ == "__main__":
    unittest.main()
