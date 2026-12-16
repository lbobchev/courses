import json
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest

import threatcheck

SCRIPT = pathlib.Path(threatcheck.__file__).resolve()
STRIDE = "STRIDE"


def good_model():
    threats = [
        {"flow": "f1", "stride": letter, "status": "mitigated", "mitigation": "control " + letter}
        for letter in STRIDE
    ]
    return {
        "name": "demo",
        "elements": [
            {"id": "user", "type": "external"},
            {"id": "web", "type": "process"},
        ],
        "flows": [{"id": "f1", "from": "user", "to": "web"}],
        "threats": threats,
    }


def codes(model):
    return [code for code, _ in threatcheck.check_model(model)]


class CheckModelTests(unittest.TestCase):
    def test_complete_model_has_no_findings(self):
        self.assertEqual(threatcheck.check_model(good_model()), [])

    def test_missing_category_is_reported(self):
        model = good_model()
        model["threats"] = [t for t in model["threats"] if t["stride"] != "R"]
        findings = threatcheck.check_model(model)
        self.assertEqual([code for code, _ in findings], ["TM002"])
        self.assertIn("f1", findings[0][1])
        self.assertIn("R", findings[0][1])

    def test_flow_without_threats_misses_all_six(self):
        model = good_model()
        model["threats"] = []
        self.assertEqual(codes(model), ["TM002"] * 6)

    def test_unknown_element_in_flow(self):
        model = good_model()
        model["flows"][0]["to"] = "ghost"
        self.assertEqual(codes(model), ["TM001"])

    def test_both_ends_unknown(self):
        model = good_model()
        model["flows"][0].update({"from": "a", "to": "b"})
        self.assertEqual(codes(model), ["TM001", "TM001"])

    def test_missing_end_is_unknown(self):
        model = good_model()
        del model["flows"][0]["from"]
        self.assertEqual(codes(model), ["TM001"])

    def test_threat_for_unknown_flow(self):
        model = good_model()
        model["threats"].append({"flow": "f9", "stride": "S", "status": "accepted", "reason": "x"})
        self.assertEqual(codes(model), ["TM003"])

    def test_invalid_stride_letter(self):
        model = good_model()
        model["threats"][0]["stride"] = "Q"
        self.assertEqual(sorted(codes(model)), ["TM002", "TM004"])

    def test_lowercase_stride_letter_is_invalid(self):
        model = good_model()
        model["threats"][1]["stride"] = "t"
        self.assertIn("TM004", codes(model))

    def test_mitigated_needs_text(self):
        model = good_model()
        model["threats"][0]["mitigation"] = "  "
        self.assertEqual(codes(model), ["TM005"])

    def test_accepted_needs_reason(self):
        model = good_model()
        model["threats"][2] = {"flow": "f1", "stride": "R", "status": "accepted"}
        self.assertEqual(codes(model), ["TM005"])

    def test_accepted_with_reason_is_fine(self):
        model = good_model()
        model["threats"][2] = {"flow": "f1", "stride": "R", "status": "accepted", "reason": "low impact"}
        self.assertEqual(codes(model), [])

    def test_not_applicable_needs_reason(self):
        model = good_model()
        model["threats"][3] = {"flow": "f1", "stride": "I", "status": "not_applicable", "reason": ""}
        self.assertEqual(codes(model), ["TM005"])

    def test_not_applicable_with_reason_is_fine(self):
        model = good_model()
        model["threats"][3] = {"flow": "f1", "stride": "I", "status": "not_applicable", "reason": "public data"}
        self.assertEqual(codes(model), [])

    def test_invalid_status(self):
        model = good_model()
        model["threats"][0]["status"] = "done"
        self.assertEqual(codes(model), ["TM005"])

    def test_duplicate_flow_id(self):
        model = good_model()
        model["flows"].append(dict(model["flows"][0]))
        self.assertEqual(codes(model), ["TM006"])

    def test_duplicate_element_id(self):
        model = good_model()
        model["elements"].append({"id": "web", "type": "process"})
        self.assertEqual(codes(model), ["TM006"])

    def test_findings_are_sorted(self):
        model = good_model()
        model["flows"][0]["to"] = "ghost"
        model["threats"] = model["threats"][:3]
        result = threatcheck.check_model(model)
        self.assertEqual(result, sorted(result))
        self.assertEqual(result[0][0], "TM001")

    def test_two_flows_are_checked_one_by_one(self):
        model = good_model()
        model["flows"].append({"id": "f2", "from": "web", "to": "user"})
        self.assertEqual(codes(model), ["TM002"] * 6)


class LoadModelTests(unittest.TestCase):
    def setUp(self):
        self.folder = pathlib.Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.folder, ignore_errors=True)

    def write(self, text):
        path = self.folder / "model.json"
        path.write_text(text, encoding="utf-8")
        return path

    def test_load_valid_model(self):
        model = threatcheck.load_model(self.write(json.dumps(good_model())))
        self.assertEqual(model["name"], "demo")

    def test_missing_file(self):
        with self.assertRaises(threatcheck.ModelError):
            threatcheck.load_model(self.folder / "nothing.json")

    def test_invalid_json(self):
        with self.assertRaises(threatcheck.ModelError) as context:
            threatcheck.load_model(self.write("{not json"))
        self.assertIn("JSON", str(context.exception))

    def test_top_level_must_be_object(self):
        with self.assertRaises(threatcheck.ModelError):
            threatcheck.load_model(self.write("[]"))

    def test_lists_are_required(self):
        with self.assertRaises(threatcheck.ModelError) as context:
            threatcheck.load_model(self.write(json.dumps({"elements": [], "flows": []})))
        self.assertIn("threats", str(context.exception))

    def test_items_must_be_objects(self):
        model = good_model()
        model["flows"] = ["f1"]
        with self.assertRaises(threatcheck.ModelError):
            threatcheck.load_model(self.write(json.dumps(model)))

    def test_ids_must_be_text(self):
        model = good_model()
        model["elements"][0]["id"] = 5
        with self.assertRaises(threatcheck.ModelError):
            threatcheck.load_model(self.write(json.dumps(model)))


class CommandLineTests(unittest.TestCase):
    def setUp(self):
        self.folder = pathlib.Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.folder, ignore_errors=True)

    def run_cli(self, *args):
        return subprocess.run([sys.executable, "-I", str(SCRIPT), *args], capture_output=True, text=True, timeout=30)

    def test_clean_model_exit_0(self):
        path = self.folder / "m.json"
        path.write_text(json.dumps(good_model()), encoding="utf-8")
        result = self.run_cli(str(path))
        self.assertEqual((result.returncode, result.stdout), (0, ""))

    def test_findings_exit_1(self):
        model = good_model()
        model["threats"] = []
        path = self.folder / "m.json"
        path.write_text(json.dumps(model), encoding="utf-8")
        result = self.run_cli(str(path))
        self.assertEqual(result.returncode, 1)
        self.assertEqual(len(result.stdout.splitlines()), 6)
        self.assertTrue(result.stdout.startswith("TM002 "))

    def test_unreadable_model_exit_2(self):
        result = self.run_cli(str(self.folder / "none.json"))
        self.assertEqual(result.returncode, 2)
        self.assertIn("error:", result.stderr)

    def test_no_argument_exit_2(self):
        self.assertEqual(self.run_cli().returncode, 2)


if __name__ == "__main__":
    unittest.main()
