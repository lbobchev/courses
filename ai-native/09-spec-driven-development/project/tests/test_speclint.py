import io
import unittest
from contextlib import redirect_stdout
from pathlib import Path

import speclint

FIXTURES = Path(__file__).resolve().parent / "fixtures"
GOOD = (FIXTURES / "good_spec.md").read_text(encoding="utf-8")
VAGUE = (FIXTURES / "vague_spec.md").read_text(encoding="utf-8")


class ParseSectionsTest(unittest.TestCase):
    def test_splits_on_level_two_headings(self):
        sections = speclint.parse_sections(GOOD)
        self.assertEqual(
            list(sections),
            ["goal", "files", "signatures", "do not touch", "verification"],
        )

    def test_body_is_stripped(self):
        sections = speclint.parse_sections(GOOD)
        self.assertTrue(sections["goal"].startswith("Make `fetch_json`"))
        self.assertFalse(sections["goal"].endswith("\n"))

    def test_heading_inside_code_fence_is_not_a_section(self):
        text = "## Goal\n\nx\n\n```\n## Files\n```\n"
        self.assertEqual(list(speclint.parse_sections(text)), ["goal"])

    def test_trailing_colon_and_case_are_normalised(self):
        self.assertIn("goal", speclint.parse_sections("## GOAL:\n\nx\n"))


class MissingSectionsTest(unittest.TestCase):
    def test_complete_spec_has_none_missing(self):
        self.assertEqual(speclint.missing_sections(speclint.parse_sections(GOOD)), [])

    def test_reports_missing_in_required_order(self):
        sections = speclint.parse_sections(VAGUE)
        self.assertEqual(
            speclint.missing_sections(sections), ["signatures", "do not touch"]
        )

    def test_empty_body_counts_as_missing(self):
        sections = {"goal": "", "files": "x"}
        self.assertIn("goal", speclint.missing_sections(sections))

    def test_heading_with_suffix_matches(self):
        sections = {name: "x" for name in ("goal", "files", "signatures", "verification")}
        sections["do not touch list"] = "x"
        self.assertEqual(speclint.missing_sections(sections), [])


class FindVagueTest(unittest.TestCase):
    def test_finds_words_with_line_numbers(self):
        findings = speclint.find_vague("one\nMake it Robust and fast.\n")
        self.assertEqual(
            findings,
            [speclint.Finding(2, "robust"), speclint.Finding(2, "fast")],
        )

    def test_phrases_match(self):
        findings = speclint.find_vague("Do it as needed.\n")
        self.assertEqual(findings, [speclint.Finding(1, "as needed")])

    def test_whole_words_only(self):
        self.assertEqual(speclint.find_vague("breakfast cleaner simplest\n"), [])

    def test_code_spans_and_fences_are_ignored(self):
        text = "Use `fast` here.\n```\nfast clean\n```\nok\n"
        self.assertEqual(speclint.find_vague(text), [])

    def test_results_are_sorted_by_line(self):
        findings = speclint.find_vague("clean\n\nsimple\n")
        self.assertEqual([f.line for f in findings], [1, 3])


class ParseChecksTest(unittest.TestCase):
    def test_command_and_expected(self):
        body = "- `make test` -> `14 passed, 0 failed`"
        self.assertEqual(
            speclint.parse_checks(body),
            [speclint.Check("make test", "14 passed, 0 failed")],
        )

    def test_missing_expected_is_none(self):
        self.assertEqual(
            speclint.parse_checks("- `make test`"), [speclint.Check("make test", None)]
        )

    def test_lines_without_command_are_skipped(self):
        self.assertEqual(speclint.parse_checks("- Check that it works"), [])

    def test_plain_text_expected(self):
        checks = speclint.parse_checks("* `ls` -> exit code 0")
        self.assertEqual(checks[0].expected, "exit code 0")


class LintTest(unittest.TestCase):
    def test_good_spec_is_ok(self):
        report = speclint.lint(GOOD)
        self.assertTrue(report.ok)
        self.assertEqual(report.errors, [])
        self.assertEqual(report.warnings, [])

    def test_vague_spec_has_errors_and_warnings(self):
        report = speclint.lint(VAGUE)
        self.assertFalse(report.ok)
        self.assertIn("missing section: signatures", report.errors)
        self.assertIn("missing section: do not touch", report.errors)
        self.assertIn("verification: no expected result for `make test`", report.errors)
        self.assertIn("line 5: vague word 'fast'", report.warnings)
        self.assertIn("line 5: vague word 'robust'", report.warnings)

    def test_verification_without_command_is_an_error(self):
        text = GOOD.replace("- `make test` -> `14 passed, 0 failed`\n", "").replace(
            "- `python3 -m py_compile src/fetch.py` -> `exit code 0`\n", "Run it.\n"
        )
        self.assertIn("verification: no command found", speclint.lint(text).errors)


class ChecklistTest(unittest.TestCase):
    def test_file_entries(self):
        body = "- `a.py`: add x\n- `b.py`\n"
        self.assertEqual(
            speclint.file_entries(body), [("a.py", "add x"), ("b.py", "")]
        )

    def test_checklist_text(self):
        expected = (
            "# Tasks\n"
            "\n"
            "- [ ] 1. Change `src/fetch.py`: add the retry loop\n"
            "- [ ] 2. Change `tests/test_fetch.py`: add three tests for the retry loop\n"
            "- [ ] Run `make test` and expect `14 passed, 0 failed`\n"
            "- [ ] Run `python3 -m py_compile src/fetch.py` and expect `exit code 0`\n"
            "- [ ] Review the diff against the do-not-touch list\n"
        )
        self.assertEqual(speclint.task_checklist(GOOD), expected)


class CliTest(unittest.TestCase):
    def run_main(self, args):
        out = io.StringIO()
        with redirect_stdout(out):
            code = speclint.main(args)
        return code, out.getvalue()

    def test_exit_zero_and_checklist_for_good_spec(self):
        code, out = self.run_main([str(FIXTURES / "good_spec.md"), "--checklist"])
        self.assertEqual(code, 0)
        self.assertIn("- [ ] 1. Change `src/fetch.py`", out)

    def test_exit_one_for_vague_spec(self):
        code, out = self.run_main([str(FIXTURES / "vague_spec.md")])
        self.assertEqual(code, 1)
        self.assertIn("ERROR missing section: signatures", out)
        self.assertIn("WARN  line 5: vague word 'robust'", out)


if __name__ == "__main__":
    unittest.main()
