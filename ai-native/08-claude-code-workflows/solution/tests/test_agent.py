import re
import unittest

from helpers import read, split_front_matter

READ_ONLY = {"Read", "Grep", "Glob", "Bash"}
ALIASES = {"sonnet", "opus", "haiku", "fable", "inherit"}
EFFORTS = {"low", "medium", "high", "xhigh", "max"}


class AgentTests(unittest.TestCase):
    def setUp(self):
        self.fields, self.body = split_front_matter(read(".claude", "agents", "code-reviewer.md"))

    def test_name_is_valid(self):
        name = self.fields["name"]
        self.assertEqual(name, "code-reviewer")
        self.assertNotIn(":", name)
        self.assertLessEqual(len(name), 256)
        self.assertFalse(name.startswith("-"))

    def test_description_tells_claude_when_to_delegate(self):
        description = self.fields["description"]
        self.assertIn("Use proactively", description)
        self.assertGreater(len(description), 30)

    def test_tools_are_read_only(self):
        tools = {t.strip() for t in self.fields["tools"].split(",")}
        self.assertTrue(tools)
        self.assertTrue(tools <= READ_ONLY, tools - READ_ONLY)
        self.assertFalse(tools & {"Edit", "Write", "NotebookEdit"})

    def test_model_is_an_alias_or_a_full_model_id(self):
        model = self.fields["model"]
        self.assertTrue(model in ALIASES or re.fullmatch(r"claude-[a-z0-9-]+", model), model)

    def test_effort_is_documented(self):
        self.assertIn(self.fields["effort"], EFFORTS)

    def test_max_turns_is_a_positive_integer(self):
        self.assertIsInstance(self.fields["maxTurns"], int)
        self.assertGreater(self.fields["maxTurns"], 0)

    def test_prompt_body_gives_numbered_steps_and_a_report_format(self):
        self.assertIn("\n1. ", self.body)
        self.assertIn("file:line", self.body)

    def test_prompt_body_says_that_the_agent_never_changes_files(self):
        self.assertIn("never change files", self.body)


if __name__ == "__main__":
    unittest.main()
