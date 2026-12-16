import contextlib
import io
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

from gate import main, read_rows, write_rows
from runner import Row

ROOT = os.path.join(os.path.dirname(__file__), "..")


def run_main(argv):
    with contextlib.redirect_stdout(io.StringIO()):
        return main(argv)


def rows(scores):
    return [Row(case_id, 0, "ok", score=score, tags=("t",), usage={"input_tokens": 5}) for case_id, score in scores.items()]


class GateTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.folder)

    def path(self, name, scores):
        path = os.path.join(self.folder, name)
        write_rows(path, rows(scores))
        return path

    def test_rows_survive_a_round_trip(self):
        path = self.path("a.jsonl", {"x": 1.0, "y": 0.0})
        self.assertEqual(read_rows(path), rows({"x": 1.0, "y": 0.0}))

    def test_improvement_passes(self):
        base = self.path("base.jsonl", {f"c{i}": 0.0 for i in range(20)})
        cand = self.path("cand.jsonl", {f"c{i}": 1.0 for i in range(20)})
        self.assertEqual(run_main([base, cand]), 0)

    def test_regression_fails(self):
        base = self.path("base.jsonl", {f"c{i}": 1.0 for i in range(20)})
        cand = self.path("cand.jsonl", {f"c{i}": 0.0 for i in range(20)})
        self.assertEqual(run_main([base, cand]), 1)

    def test_minimum_mean_can_fail_a_run_without_a_regression(self):
        scores = {f"c{i}": float(i % 2) for i in range(20)}
        base, cand = self.path("base.jsonl", scores), self.path("cand.jsonl", scores)
        self.assertEqual(run_main([base, cand]), 0)
        self.assertEqual(run_main([base, cand, "--min-mean", "0.9"]), 1)

    def test_bad_input_gives_exit_code_two(self):
        base = self.path("base.jsonl", {"a": 1.0})
        self.assertEqual(run_main([base, os.path.join(self.folder, "missing.jsonl")]), 2)
        self.assertEqual(run_main([base, self.path("other.jsonl", {"b": 1.0})]), 2)
        broken = os.path.join(self.folder, "broken.jsonl")
        with open(broken, "w", encoding="utf-8") as handle:
            handle.write("not json\n")
        self.assertEqual(run_main([base, broken]), 2)

    def test_summary_line_is_printed(self):
        base = self.path("base.jsonl", {f"c{i}": 0.0 for i in range(20)})
        cand = self.path("cand.jsonl", {f"c{i}": 1.0 for i in range(20)})
        result = subprocess.run(
            [sys.executable, "-B", os.path.join(ROOT, "gate.py"), base, cand],
            capture_output=True,
            text=True,
            cwd=self.folder,
        )
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout.strip(), "gate: PASS delta=+1.000 ci=[+1.000, +1.000] mean=1.000 cases=20")

    def test_exit_code_of_the_script_on_a_regression(self):
        base = self.path("base.jsonl", {f"c{i}": 1.0 for i in range(20)})
        cand = self.path("cand.jsonl", {f"c{i}": 0.0 for i in range(20)})
        result = subprocess.run(
            [sys.executable, "-B", os.path.join(ROOT, "gate.py"), base, cand], capture_output=True, text=True, cwd=self.folder
        )
        self.assertEqual(result.returncode, 1)
        self.assertTrue(result.stdout.startswith("gate: FAIL"))


if __name__ == "__main__":
    unittest.main()
