import unittest
from pathlib import Path

from baselinediff.compare import diff, evaluate
from baselinediff.loader import load_json, validate_baseline, validate_export
from baselinediff.model import BaselineError

FIXTURES = Path(__file__).resolve().parent.parent / "fixtures"


def run(baseline_name, export_name):
    baseline = validate_baseline(load_json(FIXTURES / baseline_name))
    export = validate_export(load_json(FIXTURES / export_name))
    return {r.id: r for r in diff(baseline, export)}


class EvaluateTests(unittest.TestCase):
    def test_eq_and_ne(self):
        self.assertTrue(evaluate("eq", 1, 1))
        self.assertFalse(evaluate("eq", 1, 2))
        self.assertTrue(evaluate("ne", "Block", "Audit"))
        self.assertFalse(evaluate("ne", 1, 1))

    def test_bool_is_not_an_integer(self):
        self.assertFalse(evaluate("eq", 1, True))
        self.assertFalse(evaluate("eq", True, 1))
        self.assertFalse(evaluate("eq", False, 0))
        self.assertTrue(evaluate("eq", True, True))

    def test_string_is_not_a_number(self):
        self.assertFalse(evaluate("eq", "14", 14))

    def test_in_and_not_in(self):
        self.assertTrue(evaluate("in", "Warn", ["Block", "Warn"]))
        self.assertFalse(evaluate("in", "Audit", ["Block", "Warn"]))
        self.assertFalse(evaluate("in", 1, [True]))
        self.assertTrue(evaluate("not_in", "Disabled", ["Block", "Warn"]))
        self.assertFalse(evaluate("not_in", "Block", ["Block"]))

    def test_gte_and_lte(self):
        self.assertTrue(evaluate("gte", 14, 14))
        self.assertTrue(evaluate("gte", 20, 14))
        self.assertFalse(evaluate("gte", 8, 14))
        self.assertTrue(evaluate("lte", 5, 10))
        self.assertFalse(evaluate("lte", 11, 10))

    def test_range_operators_reject_non_numbers(self):
        self.assertFalse(evaluate("gte", "20", 14))
        self.assertFalse(evaluate("lte", True, 10))
        self.assertFalse(evaluate("gte", None, 14))
        self.assertTrue(evaluate("lte", 2.5, 3))

    def test_unknown_operator(self):
        with self.assertRaises(BaselineError):
            evaluate("like", 1, 1)


class DiffTests(unittest.TestCase):
    def test_good_windows_export_passes_every_setting(self):
        results = run("windows-baseline.json", "windows-export-good.json")
        failing = [r.id for r in results.values() if r.status in ("fail", "missing")]
        self.assertEqual(failing, [])
        self.assertEqual(results["local.note_build"].status, "unmanaged")

    def test_drifted_windows_export(self):
        results = run("windows-baseline.json", "windows-export-drift.json")
        status = {key: value.status for key, value in results.items()}
        self.assertEqual(status["uac.enable_lua"], "fail")
        self.assertEqual(status["uac.consent_prompt_admin"], "fail")
        self.assertEqual(status["smb1.server_enabled"], "fail")
        self.assertEqual(status["account.min_password_length"], "fail")
        self.assertEqual(status["bitlocker.recovery_key_escrowed"], "missing")
        self.assertEqual(status["bitlocker.os_drive_protection"], "pass")
        self.assertEqual(status["local.extra_setting"], "unmanaged")
        self.assertNotIn("local.note_build", status)

    def test_actual_and_expected_values_are_kept(self):
        result = run("windows-baseline.json", "windows-export-drift.json")["uac.enable_lua"]
        self.assertEqual((result.actual, result.expected, result.severity), (0, 1, "critical"))
        self.assertEqual(result.standard, "CIS WS2022 2.3.17.6")

    def test_missing_setting_has_no_actual_value(self):
        result = run("windows-baseline.json", "windows-export-drift.json")["bitlocker.recovery_key_escrowed"]
        self.assertIsNone(result.actual)

    def test_unmanaged_settings_are_informational(self):
        result = run("windows-baseline.json", "windows-export-drift.json")["local.extra_setting"]
        self.assertEqual(result.severity, "info")

    def test_macos_drift(self):
        results = run("macos-baseline.json", "macos-export-drift.json")
        self.assertEqual(results["mac.sip_enabled"].status, "missing")
        self.assertEqual(results["mac.gatekeeper_enabled"].status, "fail")
        self.assertEqual(results["mac.boot_security"].status, "fail")
        self.assertEqual(results["mac.screensaver_idle_seconds"].status, "fail")
        self.assertEqual(results["mac.firewall_enabled"].status, "pass")

    def test_platform_mismatch(self):
        baseline = validate_baseline(load_json(FIXTURES / "windows-baseline.json"))
        export = validate_export(load_json(FIXTURES / "macos-export-good.json"))
        with self.assertRaisesRegex(BaselineError, "platform mismatch"):
            diff(baseline, export)


if __name__ == "__main__":
    unittest.main()
