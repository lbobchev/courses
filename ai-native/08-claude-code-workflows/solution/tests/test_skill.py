import os
import unittest

from helpers import CLAUDE_DIR, read, split_front_matter

DOCUMENTED = {
    "name", "description", "when_to_use", "argument-hint", "arguments", "disable-model-invocation",
    "user-invocable", "allowed-tools", "disallowed-tools", "model", "effort", "context", "agent",
    "background", "hooks", "paths", "shell", "metadata", "license", "compatibility",
}


class SkillTests(unittest.TestCase):
    def setUp(self):
        path = os.path.join(".claude", "skills", "release-notes", "SKILL.md")
        self.fields, self.body = split_front_matter(read(path))

    def test_name_matches_the_folder_and_uses_lowercase_and_hyphens(self):
        self.assertEqual(self.fields["name"], "release-notes")
        self.assertRegex(self.fields["name"], r"^[a-z0-9]+(-[a-z0-9]+)*$")

    def test_description_says_what_and_when(self):
        description = self.fields["description"]
        self.assertGreater(len(description), 30)
        self.assertIn("Use when", description)

    def test_description_and_when_to_use_fit_in_1536_characters(self):
        total = len(self.fields["description"]) + len(self.fields.get("when_to_use", ""))
        self.assertLessEqual(total, 1536)

    def test_only_documented_fields_are_used(self):
        self.assertTrue(set(self.fields) <= DOCUMENTED, set(self.fields) - DOCUMENTED)

    def test_a_skill_with_side_effects_is_started_by_the_user_only(self):
        self.assertIs(self.fields["disable-model-invocation"], True)

    def test_allowed_tools_are_narrow(self):
        tools = self.fields["allowed-tools"].replace(",", " ").split()
        self.assertTrue(tools)
        self.assertNotIn("Bash", tools)
        self.assertNotIn("Write", tools)
        self.assertNotIn("Edit", tools)

    def test_declared_argument_is_used_in_the_body(self):
        self.assertEqual(self.fields["arguments"], ["version"])
        self.assertIn("$version", self.body)

    def test_body_is_short_and_has_numbered_steps(self):
        self.assertLess(len(self.body.splitlines()), 500)
        self.assertIn("\n1. ", self.body)

    def test_the_skill_folder_has_a_skill_file_only(self):
        folder = os.path.join(CLAUDE_DIR, "skills", "release-notes")
        self.assertEqual(os.listdir(folder), ["SKILL.md"])


if __name__ == "__main__":
    unittest.main()
