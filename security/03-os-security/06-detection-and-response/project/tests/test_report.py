import json
import subprocess
import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path

from logwatch.attack import TECHNIQUES, attack_entry
from logwatch.models import Finding
from logwatch.report import build_report, exit_code, render_json, render_text

ROOT = Path(__file__).resolve().parent.parent


def finding(rule="brute_force", severity="medium", technique="T1110.001", subject="203.0.113.9"):
    return Finding(rule, severity, technique, "title", datetime(2026, 12, 11, 2, 0, tzinfo=timezone.utc),
                   "web01", subject, {"n": 1}, (("auth", 3),))


class AttackTests(unittest.TestCase):
    def test_entry(self):
        self.assertEqual(attack_entry("T1070.002"),
                         {"id": "T1070.002", "name": "Indicator Removal: Clear Linux or Mac System Logs"})

    def test_every_detector_technique_is_known(self):
        for technique in ("T1110.001", "T1110.003", "T1078", "T1098", "T1136.001", "T1070.002"):
            self.assertIn(technique, TECHNIQUES)

    def test_unknown_technique(self):
        with self.assertRaises(KeyError):
            attack_entry("T0000")


class ReportTests(unittest.TestCase):
    def test_every_finding_carries_an_attack_technique(self):
        report = build_report([finding(), finding("log_cleared", "critical", "T1070.002", "dave")])
        self.assertEqual(report["total"], 2)
        for entry in report["findings"]:
            self.assertEqual(entry["attack"]["id"], entry["technique"])
        self.assertEqual(report["findings"][1]["attack"]["name"], TECHNIQUES["T1070.002"])

    def test_counts(self):
        report = build_report([finding(), finding(subject="x"), finding("odd_hour_login", "medium", "T1078", "bob")])
        self.assertEqual(report["by_rule"], {"brute_force": 2, "odd_hour_login": 1})
        self.assertEqual(report["by_technique"], {"T1078": 1, "T1110.001": 2})

    def test_entry_shape(self):
        entry = build_report([finding()])["findings"][0]
        self.assertEqual(entry["time"], "2026-12-11T02:00:00+00:00")
        self.assertEqual(entry["evidence"], [{"source": "auth", "line": 3}])
        self.assertEqual(entry["details"], {"n": 1})

    def test_empty(self):
        report = build_report([])
        self.assertEqual((report["total"], report["findings"], report["by_rule"]), (0, [], {}))

    def test_json_round_trip(self):
        report = build_report([finding()])
        self.assertEqual(json.loads(render_json(report)), report)

    def test_text_lines(self):
        text = render_text(build_report([finding()]))
        self.assertIn("1 finding(s)", text)
        self.assertIn("T1110.001", text)
        self.assertIn("brute_force", text)

    def test_exit_code(self):
        self.assertEqual(exit_code([finding(severity="medium")], "medium"), 1)
        self.assertEqual(exit_code([finding(severity="medium")], "high"), 0)
        self.assertEqual(exit_code([], "low"), 0)
        self.assertEqual(exit_code([finding(severity="critical")], "high"), 1)


class CliTests(unittest.TestCase):
    def run_cli(self, *args):
        return subprocess.run([sys.executable, "-B", "-m", "logwatch", *args], cwd=ROOT, capture_output=True, text=True)

    def test_fixture_run(self):
        completed = self.run_cli("--auth", "fixtures/auth.log", "--audit", "fixtures/audit.log")
        self.assertEqual(completed.returncode, 1)
        report = json.loads(completed.stdout)
        self.assertEqual(report["total"], 5)
        self.assertEqual(set(report["by_technique"]), {"T1110.001", "T1110.003", "T1078", "T1136.001", "T1070.002"})

    def test_auth_log_alone_still_shows_the_cleared_log(self):
        completed = self.run_cli("--fail-on", "critical", "--auth", "fixtures/auth.log")
        self.assertEqual(completed.returncode, 1)
        self.assertIn("log_cleared", json.loads(completed.stdout)["by_rule"])

    def test_audit_log_alone_finds_the_new_account(self):
        completed = self.run_cli("--fail-on", "high", "--audit", "fixtures/audit.log", "--format", "text")
        self.assertEqual(completed.returncode, 1)
        self.assertIn("T1136.001", completed.stdout)

    def test_threshold_option(self):
        completed = self.run_cli("--threshold", "50", "--auth", "fixtures/auth.log")
        self.assertNotIn("brute_force", json.loads(completed.stdout)["by_rule"])

    def test_missing_file(self):
        self.assertEqual(self.run_cli("--auth", "fixtures/none.log").returncode, 2)

    def test_needs_a_log(self):
        self.assertEqual(self.run_cli().returncode, 2)


if __name__ == "__main__":
    unittest.main()
