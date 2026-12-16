import json
import os
import unittest

from helpers import CLAUDE_DIR, REPO, read, rule_problems

MODES = {"default", "acceptEdits", "plan", "auto", "dontAsk"}
TOP_KEYS = {"permissions", "hooks", "env"}


class SettingsTests(unittest.TestCase):
    def setUp(self):
        self.settings = json.loads(read(".claude", "settings.json"))
        self.permissions = self.settings.get("permissions", {})

    def test_top_level_keys_are_known(self):
        self.assertTrue(set(self.settings) <= TOP_KEYS, set(self.settings) - TOP_KEYS)

    def test_permission_lists_are_lists_of_strings(self):
        for name in ("allow", "ask", "deny"):
            rules = self.permissions.get(name, [])
            self.assertIsInstance(rules, list)
            self.assertTrue(all(isinstance(rule, str) for rule in rules))

    def test_every_rule_has_valid_syntax(self):
        for name in ("allow", "ask", "deny"):
            for rule in self.permissions.get(name, []):
                self.assertEqual(rule_problems(rule), [], rule)

    def test_default_mode_is_a_safe_documented_mode(self):
        self.assertIn(self.permissions.get("defaultMode", "default"), MODES)

    def test_allow_rules_are_narrow(self):
        allow = self.permissions.get("allow", [])
        self.assertGreaterEqual(len(allow), 3)
        self.assertNotIn("Bash", allow)
        self.assertFalse([r for r in allow if r.startswith("Bash(rm")])
        self.assertFalse([r for r in allow if r in ("*", "mcp__*")])

    def test_allow_lists_the_test_command(self):
        self.assertIn("Bash(make test)", self.permissions.get("allow", []))

    def test_deny_blocks_git_push(self):
        self.assertTrue([r for r in self.permissions.get("deny", []) if r.startswith("Bash(git push")])

    def test_deny_protects_env_files(self):
        deny = self.permissions.get("deny", [])
        self.assertTrue(set(deny) & {"Read(./.env)", "Read(.env)", "Read(**/.env)"})

    def test_deny_protects_the_claude_folder_from_edits(self):
        self.assertTrue([r for r in self.permissions.get("deny", []) if r.startswith("Edit(") and ".claude" in r])

    def test_no_rule_is_in_two_lists(self):
        seen = set()
        for name in ("allow", "ask", "deny"):
            rules = set(self.permissions.get(name, []))
            self.assertFalse(seen & rules, seen & rules)
            seen |= rules

    def test_pre_tool_use_hook_runs_the_guard(self):
        groups = self.settings["hooks"]["PreToolUse"]
        self.assertEqual(len(groups), 1)
        self.assertEqual(groups[0]["matcher"], "Bash")
        handler = groups[0]["hooks"][0]
        self.assertEqual(handler["type"], "command")
        self.assertIn("${CLAUDE_PROJECT_DIR}/.claude/hooks/guard_bash.py", handler["command"])
        self.assertIsInstance(handler["timeout"], int)
        self.assertTrue(1 <= handler["timeout"] <= 60)
        self.assertTrue(os.path.isfile(os.path.join(CLAUDE_DIR, "hooks", "guard_bash.py")))

    def test_settings_file_has_no_secret_like_value(self):
        text = read(".claude", "settings.json")
        self.assertNotIn("sk-", text)
        self.assertNotIn("Bearer", text)


if __name__ == "__main__":
    unittest.main()
