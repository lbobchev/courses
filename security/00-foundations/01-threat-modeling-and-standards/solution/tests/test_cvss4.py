import pathlib
import subprocess
import sys
import unittest

import cvss4

SCRIPT = pathlib.Path(cvss4.__file__).resolve()
BASE = "AV:N/AC:L/AT:N/PR:N/UI:N/VC:H/VI:H/VA:H/SC:N/SI:N/SA:N"
FULL = (
    "CVSS:4.0/AV:N/AC:L/AT:N/PR:H/UI:N/VC:L/VI:L/VA:N/SC:N/SI:N/SA:N/E:A/CR:H/IR:M/AR:L"
    "/MAV:N/MAC:L/MAT:N/MPR:N/MUI:N/MVC:H/MVI:H/MVA:H/MSC:N/MSI:S/MSA:S/S:P/AU:Y/R:I/V:C/RE:H/U:Amber"
)


class ParseValidTests(unittest.TestCase):
    def test_base_only_vector(self):
        vector = cvss4.parse_vector("CVSS:4.0/" + BASE)
        self.assertEqual(len(vector), 11)
        self.assertEqual(vector["AV"], "N")
        self.assertEqual(vector["VC"], "H")

    def test_vector_with_threat_metric(self):
        vector = cvss4.parse_vector("CVSS:4.0/AV:N/AC:L/AT:N/PR:H/UI:N/VC:L/VI:L/VA:N/SC:N/SI:N/SA:N/E:A")
        self.assertEqual(vector["E"], "A")

    def test_full_vector(self):
        vector = cvss4.parse_vector(FULL)
        self.assertEqual(len(vector), 32)
        self.assertEqual(vector["U"], "Amber")
        self.assertEqual(vector["MSI"], "S")

    def test_result_keeps_the_order(self):
        keys = list(cvss4.parse_vector(FULL))
        self.assertEqual(keys[:3], ["AV", "AC", "AT"])
        self.assertEqual(keys[-1], "U")

    def test_every_allowed_value_is_accepted(self):
        for abbr, _, group, values in cvss4.METRICS:
            if group != "supplemental":
                continue
            for value in values:
                vector = cvss4.parse_vector("CVSS:4.0/" + BASE + "/" + abbr + ":" + value)
                self.assertEqual(vector[abbr], value)


class ParseInvalidTests(unittest.TestCase):
    def assert_rejected(self, text, word=None):
        with self.assertRaises(cvss4.VectorError) as context:
            cvss4.parse_vector(text)
        if word:
            self.assertIn(word, str(context.exception))

    def test_empty_string(self):
        self.assert_rejected("")

    def test_not_a_string(self):
        self.assert_rejected(None)

    def test_missing_prefix(self):
        self.assert_rejected(BASE, "CVSS:4.0/")

    def test_old_version_prefix(self):
        self.assert_rejected("CVSS:3.1/" + BASE)

    def test_lowercase_prefix(self):
        self.assert_rejected("cvss:4.0/" + BASE)

    def test_missing_base_metric(self):
        self.assert_rejected("CVSS:4.0/AV:N/AC:L/AT:N/PR:N/UI:N/VC:H/VI:H/VA:H/SC:N/SI:N", "SA")

    def test_only_prefix(self):
        self.assert_rejected("CVSS:4.0/")

    def test_duplicate_metric(self):
        self.assert_rejected("CVSS:4.0/" + BASE + "/E:A/E:P", "duplicate")

    def test_out_of_order_base(self):
        self.assert_rejected("CVSS:4.0/AC:L/AV:N/AT:N/PR:N/UI:N/VC:H/VI:H/VA:H/SC:N/SI:N/SA:N", "order")

    def test_out_of_order_optional(self):
        self.assert_rejected("CVSS:4.0/" + BASE + "/CR:H/E:A", "order")

    def test_unknown_metric(self):
        self.assert_rejected("CVSS:4.0/" + BASE + "/ZZ:N", "unknown")

    def test_invalid_value(self):
        self.assert_rejected("CVSS:4.0/AV:Q/AC:L/AT:N/PR:N/UI:N/VC:H/VI:H/VA:H/SC:N/SI:N/SA:N", "AV")

    def test_not_defined_value_in_base_metric(self):
        self.assert_rejected("CVSS:4.0/AV:X/AC:L/AT:N/PR:N/UI:N/VC:H/VI:H/VA:H/SC:N/SI:N/SA:N")

    def test_safety_value_only_for_modified_subsequent_metrics(self):
        self.assert_rejected("CVSS:4.0/" + BASE + "/MVC:S")
        self.assert_rejected("CVSS:4.0/" + BASE + "/MAV:S")

    def test_lowercase_value(self):
        self.assert_rejected("CVSS:4.0/" + BASE.replace("AV:N", "AV:n"))

    def test_trailing_slash(self):
        self.assert_rejected("CVSS:4.0/" + BASE + "/")

    def test_empty_segment(self):
        self.assert_rejected("CVSS:4.0/AV:N//AC:L/AT:N/PR:N/UI:N/VC:H/VI:H/VA:H/SC:N/SI:N/SA:N")

    def test_segment_without_colon(self):
        self.assert_rejected("CVSS:4.0/" + BASE + "/E")

    def test_extra_colon_in_value(self):
        self.assert_rejected("CVSS:4.0/AV:N:N/AC:L/AT:N/PR:N/UI:N/VC:H/VI:H/VA:H/SC:N/SI:N/SA:N")

    def test_whitespace(self):
        self.assert_rejected(" CVSS:4.0/" + BASE)
        self.assert_rejected("CVSS:4.0/" + BASE + "\n")


class MetricTableTests(unittest.TestCase):
    def test_table_lists_every_metric(self):
        table = cvss4.metric_table(cvss4.parse_vector("CVSS:4.0/" + BASE))
        self.assertEqual(len(table), len(cvss4.METRICS))
        self.assertEqual(len(table), 32)

    def test_missing_optional_metrics_show_x(self):
        table = {row[1]: row for row in cvss4.metric_table(cvss4.parse_vector("CVSS:4.0/" + BASE))}
        self.assertEqual(table["E"][3], "X")
        self.assertEqual(table["U"][3], "X")
        self.assertEqual(table["AV"][3], "N")

    def test_row_shape(self):
        table = cvss4.metric_table(cvss4.parse_vector("CVSS:4.0/" + BASE))
        self.assertEqual(table[0], ("base", "AV", "Attack Vector", "N"))

    def test_groups_in_order(self):
        groups = [row[0] for row in cvss4.metric_table(cvss4.parse_vector(FULL))]
        self.assertEqual(groups[0], "base")
        self.assertEqual(groups[11], "threat")
        self.assertEqual(groups[-1], "supplemental")


class CommandLineTests(unittest.TestCase):
    def run_cli(self, *args):
        return subprocess.run([sys.executable, "-I", str(SCRIPT), *args], capture_output=True, text=True, timeout=30)

    def test_valid_vector_exit_0(self):
        result = self.run_cli("CVSS:4.0/" + BASE)
        self.assertEqual(result.returncode, 0)
        self.assertIn("Attack Vector", result.stdout)

    def test_invalid_vector_exit_1(self):
        result = self.run_cli("CVSS:4.0/AV:N")
        self.assertEqual(result.returncode, 1)
        self.assertIn("error:", result.stderr)

    def test_no_argument_exit_2(self):
        self.assertEqual(self.run_cli().returncode, 2)


if __name__ == "__main__":
    unittest.main()
