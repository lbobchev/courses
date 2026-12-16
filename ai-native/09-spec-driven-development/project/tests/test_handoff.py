import copy
import io
import json
import unittest
from contextlib import redirect_stdout
from pathlib import Path

import handoff

FIXTURES = Path(__file__).resolve().parent / "fixtures"
STATUS = json.loads((FIXTURES / "status.json").read_text(encoding="utf-8"))


class ValidateTest(unittest.TestCase):
    def test_fixture_is_valid(self):
        self.assertEqual(handoff.validate_status(STATUS), [])

    def test_missing_keys(self):
        data = {"title": "x"}
        errors = handoff.validate_status(data)
        self.assertIn("missing key: date", errors)
        self.assertIn("missing key: done", errors)

    def test_done_item_needs_evidence(self):
        data = copy.deepcopy(STATUS)
        data["done"][0]["evidence"] = ""
        self.assertIn("done[0]: missing evidence", handoff.validate_status(data))

    def test_bad_date(self):
        data = copy.deepcopy(STATUS)
        data["date"] = "16.12.2026"
        self.assertIn("date: expected YYYY-MM-DD", handoff.validate_status(data))

    def test_verification_needs_result(self):
        data = copy.deepcopy(STATUS)
        del data["verification"][0]["result"]
        self.assertIn("verification[0]: missing result", handoff.validate_status(data))


class RenderTest(unittest.TestCase):
    def test_full_document(self):
        expected = (
            "# Handoff: Retry for the fetch helper\n"
            "\n"
            "Date: 2026-12-16\n"
            "\n"
            "## Summary\n"
            "\n"
            "The retry loop is in place. The tests for the timeout path are open.\n"
            "\n"
            "## Done\n"
            "\n"
            "- Add the retry loop to fetch_json (evidence: make test -> 14 passed, 0 failed)\n"
            "\n"
            "## Remaining\n"
            "\n"
            "1. Add the timeout test\n"
            "2. Update the README (blocked by: the timeout test)\n"
            "\n"
            "## Decisions\n"
            "\n"
            "- Use a fixed delay, not exponential backoff\n"
            "\n"
            "## Verification\n"
            "\n"
            "- `make test` -> 14 passed, 0 failed\n"
            "\n"
            "## Do not touch\n"
            "\n"
            "- `src/auth.py`\n"
            "- `vendor/`\n"
        )
        self.assertEqual(handoff.render_handoff(STATUS), expected)

    def test_empty_sections_say_none(self):
        data = copy.deepcopy(STATUS)
        data["remaining"] = []
        data.pop("decisions")
        text = handoff.render_handoff(data)
        self.assertIn("## Remaining\n\nNone.\n", text)
        self.assertIn("## Decisions\n\nNone.\n", text)

    def test_invalid_status_raises(self):
        data = copy.deepcopy(STATUS)
        data["done"][0]["evidence"] = ""
        with self.assertRaises(ValueError):
            handoff.render_handoff(data)


class FilenameTest(unittest.TestCase):
    def test_slug(self):
        self.assertEqual(
            handoff.handoff_filename("2026-12-16", "Retry for the fetch helper!"),
            "2026-12-16-retry-for-the-fetch-helper.md",
        )

    def test_slug_is_limited_to_40_characters(self):
        name = handoff.handoff_filename("2026-12-16", "a" * 100)
        self.assertEqual(name, "2026-12-16-" + "a" * 40 + ".md")


class CliTest(unittest.TestCase):
    def test_prints_document(self):
        out = io.StringIO()
        with redirect_stdout(out):
            code = handoff.main([str(FIXTURES / "status.json")])
        self.assertEqual(code, 0)
        self.assertIn("# Handoff: Retry for the fetch helper", out.getvalue())
        self.assertIn("2026-12-16-retry-for-the-fetch-helper.md", out.getvalue())


if __name__ == "__main__":
    unittest.main()
