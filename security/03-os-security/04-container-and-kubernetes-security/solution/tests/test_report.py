import json
import subprocess
import sys
import unittest
from pathlib import Path

from policycheck.finding import Finding
from policycheck.report import build_report, exit_code, render_json

ROOT = Path(__file__).resolve().parent.parent


def finding(rule, severity, location="x"):
    return Finding(rule, severity, "control", "message", location)


class ReportTests(unittest.TestCase):
    def test_sorted_by_severity_then_id(self):
        report = build_report([finding("B", "low"), finding("A", "critical"), finding("C", "high"), finding("A2", "high")])
        self.assertEqual([f["rule_id"] for f in report["findings"]], ["A", "A2", "C", "B"])

    def test_counts(self):
        report = build_report([finding("A", "high"), finding("B", "high"), finding("C", "low")])
        self.assertEqual(report["total"], 3)
        self.assertEqual(report["by_severity"], {"low": 1, "medium": 0, "high": 2, "critical": 0})

    def test_empty_report(self):
        report = build_report([])
        self.assertEqual(report["total"], 0)
        self.assertEqual(report["findings"], [])

    def test_json_round_trip(self):
        report = build_report([finding("A", "high")])
        self.assertEqual(json.loads(render_json(report)), report)

    def test_exit_code_threshold(self):
        findings = [finding("A", "medium")]
        self.assertEqual(exit_code(findings, "medium"), 1)
        self.assertEqual(exit_code(findings, "high"), 0)
        self.assertEqual(exit_code([], "low"), 0)
        self.assertEqual(exit_code([finding("A", "critical")], "high"), 1)


class CliTests(unittest.TestCase):
    def run_cli(self, *args):
        return subprocess.run([sys.executable, "-B", "-m", "policycheck", *args], cwd=ROOT,
                              capture_output=True, text=True)

    def test_clean_files_exit_zero(self):
        result = self.run_cli("samples/Dockerfile.good", "samples/pod-restricted.yaml")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["total"], 0)

    def test_bad_files_exit_one_and_report_paths(self):
        result = self.run_cli("samples/Dockerfile.bad", "samples/pod-bad.yaml")
        self.assertEqual(result.returncode, 1)
        report = json.loads(result.stdout)
        self.assertGreater(report["total"], 10)
        self.assertTrue(report["findings"][0]["location"].startswith("samples/"))

    def test_missing_file_exit_two(self):
        self.assertEqual(self.run_cli("samples/none.yaml").returncode, 2)


if __name__ == "__main__":
    unittest.main()
