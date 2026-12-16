import io
import os
import subprocess
import sys
import unittest
from contextlib import redirect_stderr, redirect_stdout

from kcheck.__main__ import main
from kcheck.check import check, exit_code, format_finding
from kcheck.loader import load_path
from kcheck.model import Finding

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def path(relative):
    return os.path.join(ROOT, relative)


def run_cli(*args):
    out = io.StringIO()
    with redirect_stdout(out), redirect_stderr(io.StringIO()):
        code = main(list(args))
    return code, out.getvalue()


class SampleTest(unittest.TestCase):
    def test_good_sample(self):
        self.assertEqual(check(load_path(path("samples/good"))), [])

    def test_bad_sample_summary(self):
        found = check(load_path(path("samples/bad")))
        counts = {}
        for finding in found:
            counts[finding.rule] = counts.get(finding.rule, 0) + 1
        self.assertEqual(
            counts,
            {"K001": 2, "K002": 2, "K003": 2, "K004": 2, "K005": 2, "K006": 2, "K007": 2, "K008": 1, "K009": 1, "K010": 2},
        )

    def test_bad_sample_uses_every_rule(self):
        self.assertEqual({f.rule for f in check(load_path(path("samples/bad")))}, {f"K{n:03d}" for n in range(1, 11)})

    def test_pod_with_all_settings_is_clean(self):
        self.assertEqual([f for f in check(load_path(path("samples/bad"))) if f.manifest == "Pod/debug"], [])

    def test_findings_are_sorted(self):
        found = check(load_path(path("samples/bad")))
        keys = [(f.manifest, f.path, f.rule) for f in found]
        self.assertEqual(keys, sorted(keys))


class FormatTest(unittest.TestCase):
    def test_format_finding(self):
        finding = Finding("K001", "error", "Deployment/web", "containers[web]", "container has no readinessProbe")
        self.assertEqual(
            format_finding(finding),
            "error K001 Deployment/web containers[web]: container has no readinessProbe",
        )

    def test_exit_code(self):
        self.assertEqual(exit_code([]), 0)
        self.assertEqual(exit_code([Finding("K002", "warning", "a", "b", "c")]), 0)
        self.assertEqual(exit_code([Finding("K002", "warning", "a", "b", "c")], strict=True), 1)
        self.assertEqual(exit_code([Finding("K001", "error", "a", "b", "c")]), 1)


class CliTest(unittest.TestCase):
    def test_good_directory(self):
        code, output = run_cli("--strict", path("samples/good"))
        self.assertEqual(code, 0)
        self.assertTrue(output.rstrip().endswith("0 finding(s) in 4 object(s)"))

    def test_bad_directory(self):
        code, output = run_cli(path("samples/bad"))
        self.assertEqual(code, 1)
        self.assertIn("K008 Deployment/legacy", output)

    def test_usage_and_missing_file(self):
        self.assertEqual(run_cli()[0], 2)
        self.assertEqual(run_cli(path("nope.yaml"))[0], 2)

    def test_module_entry_point(self):
        result = subprocess.run(
            [sys.executable, "-m", "kcheck", path("samples/good")],
            cwd=ROOT, capture_output=True, text=True, env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


class ExerciseTest(unittest.TestCase):
    def test_exercise_manifests_pass_in_strict_mode(self):
        found = check(load_path(path("exercise")))
        self.assertEqual([format_finding(f) for f in found], [])

    def test_exercise_keeps_its_purpose(self):
        manifests = load_path(path("exercise"))
        kinds = sorted(m.kind for m in manifests)
        self.assertEqual(kinds, ["Deployment", "PodDisruptionBudget", "Service"])
        deployment = next(m for m in manifests if m.kind == "Deployment")
        self.assertGreaterEqual(deployment.doc["spec"]["replicas"], 2)


if __name__ == "__main__":
    unittest.main()
