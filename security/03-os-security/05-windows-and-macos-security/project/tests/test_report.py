import json
import subprocess
import sys
import unittest
from pathlib import Path

from baselinediff.model import Result
from baselinediff.report import exit_code, render_json, render_text, summarize

ROOT = Path(__file__).resolve().parent.parent


def result(id, status, severity="high"):
    return Result(id=id, name=id, severity=severity, status=status, operator="eq",
                  expected=1, actual=0 if status == "fail" else None, standard="")


class SummaryTests(unittest.TestCase):
    def test_counts_and_score(self):
        results = [result("a", "pass"), result("b", "pass"), result("c", "fail"), result("d", "missing"),
                   result("e", "unmanaged", "info")]
        report = summarize("h", "b", results)
        self.assertEqual(report["counts"], {"pass": 2, "fail": 1, "missing": 1, "unmanaged": 1})
        self.assertEqual(report["score"], 50.0)
        self.assertEqual((report["host"], report["baseline"]), ("h", "b"))

    def test_unmanaged_settings_do_not_change_the_score(self):
        report = summarize("h", "b", [result("a", "pass"), result("e", "unmanaged", "info")])
        self.assertEqual(report["score"], 100.0)

    def test_empty_input_scores_100(self):
        self.assertEqual(summarize("h", "b", [])["score"], 100.0)

    def test_gaps_come_first_ordered_by_severity(self):
        results = [result("p", "pass"), result("low", "fail", "low"), result("crit", "fail", "critical"),
                   result("u", "unmanaged", "info"), result("mid", "missing", "medium")]
        order = [r["id"] for r in summarize("h", "b", results)["results"]]
        self.assertEqual(order, ["crit", "mid", "low", "p", "u"])

    def test_score_rounds_to_one_decimal(self):
        results = [result("a", "pass"), result("b", "fail"), result("c", "fail")]
        self.assertEqual(summarize("h", "b", results)["score"], 33.3)


class ExitCodeTests(unittest.TestCase):
    def test_threshold(self):
        results = [result("a", "fail", "medium")]
        self.assertEqual(exit_code(results, "medium"), 1)
        self.assertEqual(exit_code(results, "high"), 0)

    def test_missing_counts_as_a_gap(self):
        self.assertEqual(exit_code([result("a", "missing", "critical")], "high"), 1)

    def test_pass_and_unmanaged_never_fail_the_run(self):
        self.assertEqual(exit_code([result("a", "pass", "critical"), result("b", "unmanaged", "info")], "low"), 0)


class RenderTests(unittest.TestCase):
    def test_text_lists_only_gaps_and_unmanaged(self):
        report = summarize("h", "b", [result("ok", "pass"), result("bad", "fail"), result("gone", "missing"),
                                      result("extra", "unmanaged", "info")])
        text = render_text(report)
        self.assertIn("Host: h", text)
        self.assertIn("FAIL", text)
        self.assertIn("bad", text)
        self.assertIn("MISSING", text)
        self.assertIn("UNMANAGED", text)
        self.assertNotIn("ok:", text)

    def test_json_round_trip(self):
        report = summarize("h", "b", [result("a", "fail")])
        self.assertEqual(json.loads(render_json(report)), report)


class CliTests(unittest.TestCase):
    def run_cli(self, *args):
        return subprocess.run([sys.executable, "-B", "-m", "baselinediff", *args], cwd=ROOT,
                              capture_output=True, text=True)

    def test_good_export_exits_zero(self):
        completed = self.run_cli("fixtures/macos-baseline.json", "fixtures/macos-export-good.json")
        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertEqual(json.loads(completed.stdout)["score"], 100.0)

    def test_drift_exits_one(self):
        completed = self.run_cli("fixtures/windows-baseline.json", "fixtures/windows-export-drift.json")
        self.assertEqual(completed.returncode, 1)
        self.assertEqual(json.loads(completed.stdout)["counts"]["missing"], 1)

    def test_fail_on_critical_ignores_lower_gaps(self):
        completed = self.run_cli("--fail-on", "critical", "fixtures/macos-baseline.json",
                                 "fixtures/macos-export-drift.json")
        self.assertEqual(completed.returncode, 1)
        completed = self.run_cli("--fail-on", "critical", "fixtures/windows-baseline.json",
                                 "fixtures/windows-export-good.json")
        self.assertEqual(completed.returncode, 0)

    def test_text_format(self):
        completed = self.run_cli("--format", "text", "fixtures/windows-baseline.json",
                                 "fixtures/windows-export-drift.json")
        self.assertIn("FAIL", completed.stdout)

    def test_platform_mismatch_exits_two(self):
        completed = self.run_cli("fixtures/windows-baseline.json", "fixtures/macos-export-good.json")
        self.assertEqual(completed.returncode, 2)
        self.assertIn("platform mismatch", completed.stderr)


if __name__ == "__main__":
    unittest.main()
