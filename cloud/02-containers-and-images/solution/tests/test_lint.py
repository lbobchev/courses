import io
import os
import subprocess
import sys
import unittest
from contextlib import redirect_stdout

from dflint.__main__ import main
from dflint.lint import exit_code, format_finding, lint
from dflint.model import Finding

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def read(relative):
    with open(os.path.join(ROOT, relative), encoding="utf-8") as handle:
        return handle.read()


class SampleTest(unittest.TestCase):
    def test_good_sample_has_no_findings(self):
        self.assertEqual(lint(read("samples/good.Dockerfile")), [])

    def test_bad_sample_findings(self):
        found = [(f.line, f.rule) for f in lint(read("samples/bad.Dockerfile"))]
        self.assertEqual(
            found,
            [
                (1, "DF001"), (1, "DF002"), (1, "DF010"), (2, "DF006"), (3, "DF006"), (4, "DF005"),
                (6, "DF007"), (7, "DF004"), (9, "DF008"), (10, "DF003"), (11, "DF009"),
            ],
        )

    def test_all_ten_rules_fire_on_the_bad_sample(self):
        self.assertEqual({f.rule for f in lint(read("samples/bad.Dockerfile"))}, {f"DF{n:03d}" for n in range(1, 11)})

    def test_findings_are_sorted_by_line_then_rule(self):
        found = [(f.line, f.rule) for f in lint(read("samples/bad.Dockerfile"))]
        self.assertEqual(found, sorted(found))


class FormatTest(unittest.TestCase):
    def test_format_finding(self):
        finding = Finding("DF003", "error", 12, "the final stage runs as root")
        self.assertEqual(format_finding("Dockerfile", finding), "Dockerfile:12: error DF003 the final stage runs as root")

    def test_exit_code_default(self):
        self.assertEqual(exit_code([]), 0)
        self.assertEqual(exit_code([Finding("A", "info", 1, "")]), 0)
        self.assertEqual(exit_code([Finding("A", "warning", 1, "")]), 0)
        self.assertEqual(exit_code([Finding("A", "error", 1, "")]), 1)

    def test_exit_code_strict(self):
        self.assertEqual(exit_code([Finding("A", "warning", 1, "")], strict=True), 1)
        self.assertEqual(exit_code([Finding("A", "info", 1, "")], strict=True), 0)


class CliTest(unittest.TestCase):
    def run_cli(self, *args):
        out = io.StringIO()
        with redirect_stdout(out):
            code = main(list(args))
        return code, out.getvalue()

    def test_cli_reports_and_fails_on_errors(self):
        code, output = self.run_cli(os.path.join(ROOT, "samples/bad.Dockerfile"))
        self.assertEqual(code, 1)
        self.assertIn("DF001", output)
        self.assertTrue(output.rstrip().endswith("11 finding(s)"))

    def test_cli_passes_on_good_file(self):
        code, output = self.run_cli("--strict", os.path.join(ROOT, "samples/good.Dockerfile"))
        self.assertEqual(code, 0)
        self.assertTrue(output.rstrip().endswith("0 finding(s)"))

    def test_cli_usage_error(self):
        err = io.StringIO()
        from contextlib import redirect_stderr
        with redirect_stderr(err):
            self.assertEqual(main([]), 2)

    def test_module_entry_point(self):
        result = subprocess.run(
            [sys.executable, "-m", "dflint", "samples/good.Dockerfile"],
            cwd=ROOT, capture_output=True, text=True, env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
        )
        self.assertEqual(result.returncode, 0)


class ExerciseTest(unittest.TestCase):
    def test_exercise_dockerfile_passes_the_linter(self):
        findings = lint(read("exercise/Dockerfile"))
        self.assertEqual([(f.rule, f.line) for f in findings], [])

    def test_exercise_keeps_its_purpose(self):
        text = read("exercise/Dockerfile")
        self.assertGreaterEqual(sum(1 for line in text.splitlines() if line.upper().startswith("FROM ")), 2)
        self.assertIn("EXPOSE 8080", text)
        self.assertIn("COPY --from=build", text)
        self.assertIn("tini", text)


if __name__ == "__main__":
    unittest.main()
