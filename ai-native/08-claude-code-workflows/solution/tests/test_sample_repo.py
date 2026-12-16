import os
import subprocess
import sys
import unittest

from helpers import REPO


class SampleRepoTests(unittest.TestCase):
    def test_the_commands_in_claude_md_work(self):
        result = subprocess.run(
            [sys.executable, "-B", "-m", "unittest", "discover", "-s", "tests"],
            cwd=REPO,
            capture_output=True,
            text=True,
            timeout=60,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Ran 3 tests", result.stderr)

    def test_the_required_files_exist(self):
        for path in (
            "CLAUDE.md",
            ".claude/settings.json",
            ".claude/hooks/guard_bash.py",
            ".claude/skills/release-notes/SKILL.md",
            ".claude/agents/code-reviewer.md",
        ):
            self.assertTrue(os.path.isfile(os.path.join(REPO, path)), path)


if __name__ == "__main__":
    unittest.main()
