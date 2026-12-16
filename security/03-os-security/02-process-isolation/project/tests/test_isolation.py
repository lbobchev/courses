import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import isolation as iso

STATUS_TEXT = """Name:\tdemo
NoNewPrivs:\t1
Seccomp:\t2
Seccomp_filters:\t1
CapInh:\t0000000000000000
CapPrm:\t0000000000000400
CapEff:\t0000000000000400
CapBnd:\t000001ffffffffff
CapAmb:\t0000000000000000
"""

GOOD = {
    "defaultAction": "SCMP_ACT_ERRNO",
    "architectures": ["SCMP_ARCH_X86_64"],
    "syscalls": [
        {"names": ["read", "write", "close", "exit_group", "openat"], "action": "SCMP_ACT_ALLOW"},
    ],
}


def rules(findings) -> list[str]:
    return sorted(f.rule for f in findings)


class CapabilityTests(unittest.TestCase):
    def test_zero_mask(self):
        self.assertEqual(iso.decode_caps("0000000000000000"), [])

    def test_single_capability(self):
        self.assertEqual(iso.decode_caps("0000000000000400"), ["CAP_NET_BIND_SERVICE"])

    def test_two_capabilities_in_bit_order(self):
        self.assertEqual(iso.decode_caps("0000000000200001"), ["CAP_CHOWN", "CAP_SYS_ADMIN"])

    def test_full_bounding_set_has_41_names(self):
        names = iso.decode_caps("000001ffffffffff")
        self.assertEqual(len(names), 41)
        self.assertEqual(names[-1], "CAP_CHECKPOINT_RESTORE")

    def test_name_table_matches_known_positions(self):
        self.assertEqual(iso.CAP_NAMES[21], "CAP_SYS_ADMIN")
        self.assertEqual(iso.CAP_NAMES[8], "CAP_SETPCAP")
        self.assertEqual(iso.CAP_NAMES[13], "CAP_NET_RAW")


class StatusTests(unittest.TestCase):
    def test_parse_fields(self):
        fields = iso.parse_proc_status(STATUS_TEXT)
        self.assertEqual(fields["Name"], "demo")
        self.assertEqual(fields["Seccomp"], "2")
        self.assertEqual(fields["CapEff"], "0000000000000400")

    def test_parse_ignores_lines_without_colon(self):
        self.assertEqual(iso.parse_proc_status("garbage\nKey:\tvalue\n"), {"Key": "value"})

    def test_describe_status(self):
        state = iso.describe_status(STATUS_TEXT)
        self.assertTrue(state["no_new_privs"])
        self.assertEqual(state["seccomp"], 2)
        self.assertEqual(state["caps_effective"], ["CAP_NET_BIND_SERVICE"])
        self.assertEqual(len(state["caps_bounding"]), 41)

    def test_describe_status_without_seccomp_line(self):
        state = iso.describe_status("NoNewPrivs:\t0\nCapEff:\t0000000000000000\nCapBnd:\t0000000000000000\n")
        self.assertIsNone(state["seccomp"])
        self.assertFalse(state["no_new_privs"])

    def test_live_status_of_this_process(self):
        text = Path("/proc/self/status").read_text()
        if "Seccomp:" not in text:
            self.skipTest("the kernel has no seccomp support")
        state = iso.describe_status(text)
        self.assertIn(state["seccomp"], (0, 1, 2))


class FeatureTests(unittest.TestCase):
    def make_proc(self, status: str, cgroup: str) -> Path:
        root = Path(tempfile.mkdtemp())
        self.addCleanup(lambda: __import__("shutil").rmtree(root, ignore_errors=True))
        (root / "self").mkdir()
        (root / "self" / "status").write_text(status)
        (root / "self" / "cgroup").write_text(cgroup)
        return root

    def test_features_from_a_fixture(self):
        proc = self.make_proc(STATUS_TEXT, "0::/user.slice\n")
        lsm = proc / "lsm"
        lsm.write_text("capability,landlock,yama\n")
        found = iso.kernel_features(str(proc), str(lsm))
        self.assertEqual(found, {"seccomp": True, "no_new_privs": True, "cgroup2": True, "landlock": True})

    def test_missing_features(self):
        proc = self.make_proc("Name:\tx\n", "12:memory:/a\n")
        found = iso.kernel_features(str(proc), str(proc / "absent"))
        self.assertEqual(found, {"seccomp": False, "no_new_privs": False, "cgroup2": False, "landlock": False})

    def test_live_features_return_booleans(self):
        found = iso.kernel_features()
        self.assertEqual(set(found), {"seccomp", "no_new_privs", "cgroup2", "landlock"})
        self.assertTrue(all(isinstance(v, bool) for v in found.values()))


class ProfileTests(unittest.TestCase):
    def test_good_profile_is_clean(self):
        self.assertEqual(iso.check_profile(GOOD), [])

    def test_default_allow_is_reported(self):
        profile = {"defaultAction": "SCMP_ACT_ALLOW", "architectures": ["SCMP_ARCH_X86_64"], "syscalls": []}
        found = rules(iso.check_profile(profile))
        self.assertIn("SEC-001", found)
        self.assertIn("SEC-004", found)

    def test_default_log_is_reported(self):
        profile = {"defaultAction": "SCMP_ACT_LOG", "architectures": ["SCMP_ARCH_X86_64"]}
        self.assertIn("SEC-001", rules(iso.check_profile(profile)))

    def test_missing_architectures(self):
        profile = copy.deepcopy(GOOD)
        del profile["architectures"]
        found = iso.check_profile(profile)
        self.assertEqual([(f.rule, f.severity) for f in found], [("SEC-003", "medium")])

    def test_dangerous_calls_in_an_allow_rule(self):
        profile = copy.deepcopy(GOOD)
        profile["syscalls"].append({"names": ["ptrace", "mount", "personality"], "action": "SCMP_ACT_ALLOW"})
        found = {(f.rule, f.severity, f.detail.split()[0]) for f in iso.check_profile(profile)}
        self.assertEqual(
            found,
            {("SEC-002", "high", "ptrace"), ("SEC-002", "high", "mount"), ("SEC-002", "medium", "personality")},
        )

    def test_dangerous_call_with_arguments_is_low(self):
        profile = copy.deepcopy(GOOD)
        profile["syscalls"].append(
            {"names": ["personality"], "action": "SCMP_ACT_ALLOW", "args": [{"index": 0, "value": 0, "op": "SCMP_CMP_EQ"}]}
        )
        found = iso.check_profile(profile)
        self.assertEqual([(f.rule, f.severity) for f in found], [("SEC-006", "low")])

    def test_deny_list_with_gaps(self):
        profile = {
            "defaultAction": "SCMP_ACT_ALLOW",
            "architectures": ["SCMP_ARCH_X86_64"],
            "syscalls": [{"names": ["ptrace", "mount", "bpf"], "action": "SCMP_ACT_ERRNO"}],
        }
        found = {f.rule: f for f in iso.check_profile(profile)}
        self.assertIn("SEC-004", found)
        self.assertNotIn("ptrace", found["SEC-004"].detail)
        self.assertNotIn("bpf", found["SEC-004"].detail)
        self.assertIn("unshare", found["SEC-004"].detail)

    def test_fully_denied_list_has_no_gap_finding(self):
        profile = {
            "defaultAction": "SCMP_ACT_ALLOW",
            "architectures": ["SCMP_ARCH_X86_64"],
            "syscalls": [{"names": sorted(iso.DANGEROUS), "action": "SCMP_ACT_KILL_PROCESS"}],
        }
        self.assertEqual(rules(iso.check_profile(profile)), ["SEC-001"])

    def test_duplicate_names(self):
        profile = copy.deepcopy(GOOD)
        profile["syscalls"].append({"names": ["read"], "action": "SCMP_ACT_ERRNO"})
        found = iso.check_profile(profile)
        self.assertEqual([(f.rule, f.subject) for f in found], [("SEC-005", "syscalls[1]")])

    def test_invalid_profiles(self):
        self.assertEqual(rules(iso.check_profile([])), ["SEC-000"])
        self.assertEqual(rules(iso.check_profile({"defaultAction": "SCMP_ACT_NOPE"})), ["SEC-000"])
        bad_rule = {"defaultAction": "SCMP_ACT_ERRNO", "syscalls": [{"names": [], "action": "SCMP_ACT_ALLOW"}]}
        self.assertEqual(rules(iso.check_profile(bad_rule)), ["SEC-000"])
        bad_action = {"defaultAction": "SCMP_ACT_ERRNO", "syscalls": [{"names": ["read"], "action": "ALLOW"}]}
        self.assertEqual(rules(iso.check_profile(bad_action)), ["SEC-000"])

    def test_invalid_profile_stops_other_checks(self):
        self.assertEqual(len(iso.check_profile({"defaultAction": "SCMP_ACT_NOPE"})), 1)


class ReportTests(unittest.TestCase):
    def test_report_shape_and_order(self):
        profile = {"defaultAction": "SCMP_ACT_ALLOW", "syscalls": [{"names": ["personality"], "action": "SCMP_ACT_ALLOW"}]}
        data = json.loads(iso.render_report(iso.check_profile(profile)))
        severities = [f["severity"] for f in data["findings"]]
        self.assertEqual(severities, sorted(severities, key=iso.SEVERITY_RANK.get))
        self.assertEqual(data["summary"]["total"], len(data["findings"]))
        self.assertEqual(set(data["findings"][0]), {"rule", "severity", "subject", "detail"})

    def test_empty_report(self):
        data = json.loads(iso.render_report([]))
        self.assertEqual(data["summary"], {"critical": 0, "high": 0, "medium": 0, "low": 0, "total": 0})
        self.assertEqual(data["findings"], [])

    def test_main_exit_codes(self):
        import contextlib
        import io

        folder = Path(tempfile.mkdtemp())
        self.addCleanup(lambda: __import__("shutil").rmtree(folder, ignore_errors=True))
        good = folder / "good.json"
        good.write_text(json.dumps(GOOD))
        bad = folder / "bad.json"
        bad.write_text(json.dumps({"defaultAction": "SCMP_ACT_ALLOW"}))
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(iso.main(["isolation.py", str(good)]), 0)
            self.assertEqual(iso.main(["isolation.py", str(bad)]), 1)
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(iso.main(["isolation.py", str(folder / "none.json")]), 2)
            self.assertEqual(iso.main(["isolation.py"]), 2)


if __name__ == "__main__":
    unittest.main()
