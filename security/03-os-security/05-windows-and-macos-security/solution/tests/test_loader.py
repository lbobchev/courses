import json
import tempfile
import unittest
from pathlib import Path

from baselinediff.loader import load_json, validate_baseline, validate_export
from baselinediff.model import BaselineError

FIXTURES = Path(__file__).resolve().parent.parent / "fixtures"


def baseline(*settings):
    return {"platform": "windows", "name": "t", "settings": list(settings)}


def setting(**overrides):
    item = {"id": "a", "name": "A", "expected": 1, "severity": "high"}
    item.update(overrides)
    return item


class ValidateBaselineTests(unittest.TestCase):
    def test_fixtures_are_valid(self):
        for name in ("windows-baseline.json", "macos-baseline.json"):
            with self.subTest(name=name):
                data = validate_baseline(load_json(FIXTURES / name))
                self.assertGreater(len(data["settings"]), 5)

    def test_defaults_are_filled(self):
        item = validate_baseline(baseline(setting()))["settings"][0]
        self.assertEqual(item["operator"], "eq")
        self.assertEqual(item["standard"], "")

    def test_null_expected_value_is_allowed(self):
        validate_baseline(baseline(setting(expected=None)))

    def test_missing_top_level_fields(self):
        for key in ("platform", "name", "settings"):
            data = baseline(setting())
            del data[key]
            with self.subTest(key=key), self.assertRaises(BaselineError):
                validate_baseline(data)

    def test_missing_setting_fields(self):
        for key in ("id", "name", "expected", "severity"):
            item = setting()
            del item[key]
            with self.subTest(key=key), self.assertRaises(BaselineError):
                validate_baseline(baseline(item))

    def test_duplicate_id(self):
        with self.assertRaisesRegex(BaselineError, "duplicate"):
            validate_baseline(baseline(setting(), setting()))

    def test_unknown_operator_and_severity(self):
        with self.assertRaisesRegex(BaselineError, "operator"):
            validate_baseline(baseline(setting(operator="like")))
        with self.assertRaisesRegex(BaselineError, "severity"):
            validate_baseline(baseline(setting(severity="urgent")))

    def test_list_operators_need_a_list(self):
        with self.assertRaisesRegex(BaselineError, "list"):
            validate_baseline(baseline(setting(operator="in", expected=1)))

    def test_not_a_mapping(self):
        with self.assertRaises(BaselineError):
            validate_baseline([])


class ExportAndFileTests(unittest.TestCase):
    def test_export_fixtures_are_valid(self):
        for name in ("windows-export-good.json", "macos-export-drift.json"):
            validate_export(load_json(FIXTURES / name))

    def test_export_needs_host_and_mapping(self):
        with self.assertRaises(BaselineError):
            validate_export({"platform": "windows", "settings": {}})
        with self.assertRaises(BaselineError):
            validate_export({"platform": "windows", "host": "h", "settings": []})

    def test_invalid_json_is_reported(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "bad.json"
            path.write_text("{not json", encoding="utf-8")
            with self.assertRaisesRegex(BaselineError, "invalid JSON"):
                load_json(path)


if __name__ == "__main__":
    unittest.main()
