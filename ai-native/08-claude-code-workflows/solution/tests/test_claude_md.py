import re
import unittest

from helpers import REPO, read
import os

REQUIRED = ["Commands", "Code style", "Testing", "Do not touch"]
VAGUE = ["be careful", "clean code", "best practice", "as needed", "when appropriate", "high quality", "properly"]


def sections(text):
    result, current = {}, None
    for line in text.split("\n"):
        if line.startswith("## "):
            current = line[3:].strip()
            result[current] = []
        elif current is not None and line.strip():
            result[current].append(line.strip())
    return result


class ClaudeMdTests(unittest.TestCase):
    def setUp(self):
        self.text = read("CLAUDE.md")
        self.sections = sections(self.text)

    def test_starts_with_a_title(self):
        self.assertTrue(self.text.startswith("# "))

    def test_is_shorter_than_200_lines(self):
        self.assertLessEqual(len(self.text.splitlines()), 200)

    def test_has_the_required_sections(self):
        for name in REQUIRED:
            self.assertIn(name, self.sections)

    def test_each_required_section_has_bullets(self):
        for name in REQUIRED:
            bullets = [line for line in self.sections.get(name, []) if line.startswith("- ")]
            self.assertGreaterEqual(len(bullets), 2, name)

    def test_has_no_unfinished_marker(self):
        self.assertNotIn("TODO", self.text)

    def test_has_no_vague_instruction(self):
        lowered = self.text.lower()
        for phrase in VAGUE:
            self.assertNotIn(phrase, lowered)

    def test_commands_section_lists_make_test(self):
        self.assertTrue(any("`make test`" in line for line in self.sections.get("Commands", [])))

    def test_every_make_command_has_a_target(self):
        makefile = read("Makefile")
        targets = set(re.findall(r"^([A-Za-z_-]+):", makefile, re.MULTILINE))
        used = set(re.findall(r"`make ([A-Za-z_-]+)`", self.text))
        self.assertTrue(used)
        self.assertTrue(used <= targets, used - targets)

    def test_do_not_touch_names_the_protected_files(self):
        text = " ".join(self.sections.get("Do not touch", []))
        self.assertIn(".claude/settings.json", text)
        self.assertIn(".env", text)

    def test_imports_point_to_existing_files(self):
        for line in self.text.splitlines():
            if line.startswith("@"):
                self.assertTrue(os.path.exists(os.path.join(REPO, line[1:].strip())), line)


if __name__ == "__main__":
    unittest.main()
