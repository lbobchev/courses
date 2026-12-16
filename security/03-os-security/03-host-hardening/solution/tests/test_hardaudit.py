import contextlib
import io
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import hardaudit as ha

FIXTURES = Path(__file__).resolve().parent.parent / "fixtures"

GOOD_SSHD = """PermitRootLogin no
PasswordAuthentication no
MaxAuthTries 3
LoginGraceTime 30
AllowGroups ssh-users
ClientAliveInterval 300
ClientAliveCountMax 2
"""


def ids(findings) -> list[str]:
    return sorted(f.rule for f in findings)


class ParseTests(unittest.TestCase):
    def test_parse_seconds(self):
        self.assertEqual(ha.parse_seconds("30"), 30)
        self.assertEqual(ha.parse_seconds("2m"), 120)
        self.assertEqual(ha.parse_seconds("1h"), 3600)
        self.assertIsNone(ha.parse_seconds("soon"))

    def test_sshd_keywords_are_case_insensitive(self):
        self.assertEqual(ha.parse_sshd_config("PERMITROOTLOGIN no\n")["permitrootlogin"], "no")

    def test_sshd_first_value_wins(self):
        options = ha.parse_sshd_config("PermitRootLogin no\nPermitRootLogin yes\n")
        self.assertEqual(options["permitrootlogin"], "no")

    def test_sshd_equals_sign_and_comments(self):
        options = ha.parse_sshd_config("# note\nMaxAuthTries=3\n\nLoginGraceTime   45\n")
        self.assertEqual(options, {"maxauthtries": "3", "logingracetime": "45"})

    def test_sshd_match_block_is_not_global(self):
        options = ha.parse_sshd_config("PasswordAuthentication no\nMatch User bob\n  PasswordAuthentication yes\n")
        self.assertEqual(options["passwordauthentication"], "no")

    def test_parse_sysctl(self):
        values = ha.parse_sysctl("# c\nkernel.kptr_restrict = 2\nnet/ipv4/ip_forward=0\nnoise\n")
        self.assertEqual(values, {"kernel.kptr_restrict": "2", "net.ipv4.ip_forward": "0"})

    def test_parse_unit_sections_and_reset(self):
        unit = ha.parse_unit("[Service]\nUser=a\nUser=\nPrivateTmp=yes\n[Install]\nWantedBy=x\n")
        self.assertEqual(unit["Service"], {"PrivateTmp": "yes"})
        self.assertEqual(unit["Install"], {"WantedBy": "x"})

    def test_parse_unit_joins_system_call_filters(self):
        unit = ha.parse_unit("[Service]\nSystemCallFilter=@system-service\nSystemCallFilter=~@mount\n")
        self.assertEqual(unit["Service"]["SystemCallFilter"], "@system-service ~@mount")


class SshdTests(unittest.TestCase):
    def test_good_config_is_clean(self):
        self.assertEqual(ha.check_sshd(GOOD_SSHD), [])

    def test_empty_config_uses_defaults(self):
        self.assertEqual(ids(ha.check_sshd("")), ["SSH-002", "SSH-005", "SSH-006", "SSH-010", "SSH-014"])

    def test_later_duplicate_is_ignored(self):
        self.assertEqual(ha.check_sshd(GOOD_SSHD + "PermitRootLogin yes\n"), [])

    def test_root_login_yes(self):
        found = ha.check_sshd(GOOD_SSHD.replace("PermitRootLogin no", "PermitRootLogin yes"))
        self.assertEqual([(f.rule, f.severity) for f in found], [("SSH-001", "high")])

    def test_prohibit_password_is_accepted(self):
        text = GOOD_SSHD.replace("PermitRootLogin no", "PermitRootLogin prohibit-password")
        self.assertEqual(ha.check_sshd(text), [])

    def test_password_authentication_default_is_yes(self):
        text = GOOD_SSHD.replace("PasswordAuthentication no\n", "")
        self.assertEqual(ids(ha.check_sshd(text)), ["SSH-002"])

    def test_empty_passwords_are_critical(self):
        found = ha.check_sshd(GOOD_SSHD + "PermitEmptyPasswords yes\n")
        self.assertEqual([(f.rule, f.severity) for f in found], [("SSH-003", "critical")])

    def test_x11_and_user_environment(self):
        found = ha.check_sshd(GOOD_SSHD + "X11Forwarding yes\nPermitUserEnvironment yes\n")
        self.assertEqual(ids(found), ["SSH-004", "SSH-011"])

    def test_max_auth_tries_limit(self):
        self.assertEqual(ids(ha.check_sshd(GOOD_SSHD.replace("MaxAuthTries 3", "MaxAuthTries 4"))), [])
        self.assertEqual(ids(ha.check_sshd(GOOD_SSHD.replace("MaxAuthTries 3", "MaxAuthTries 5"))), ["SSH-005"])

    def test_login_grace_time_units(self):
        self.assertEqual(ids(ha.check_sshd(GOOD_SSHD.replace("LoginGraceTime 30", "LoginGraceTime 1m"))), [])
        self.assertEqual(ids(ha.check_sshd(GOOD_SSHD.replace("LoginGraceTime 30", "LoginGraceTime 2m"))), ["SSH-006"])
        self.assertEqual(ids(ha.check_sshd(GOOD_SSHD.replace("LoginGraceTime 30", "LoginGraceTime 0"))), ["SSH-006"])

    def test_weak_key_exchange(self):
        text = GOOD_SSHD + "KexAlgorithms curve25519-sha256,diffie-hellman-group14-sha1\n"
        found = ha.check_sshd(text)
        self.assertEqual([(f.rule, f.severity) for f in found], [("SSH-007", "high")])

    def test_explicit_list_without_post_quantum(self):
        found = ha.check_sshd(GOOD_SSHD + "KexAlgorithms curve25519-sha256\n")
        self.assertEqual([(f.rule, f.severity) for f in found], [("SSH-007", "medium")])

    def test_post_quantum_list_is_clean(self):
        text = GOOD_SSHD + "KexAlgorithms mlkem768x25519-sha256,curve25519-sha256\n"
        self.assertEqual(ha.check_sshd(text), [])

    def test_modifier_lists(self):
        self.assertEqual(ha.check_sshd(GOOD_SSHD + "KexAlgorithms -diffie-hellman-group14-sha1\n"), [])
        found = ha.check_sshd(GOOD_SSHD + "KexAlgorithms +diffie-hellman-group14-sha1\n")
        self.assertEqual(ids(found), ["SSH-007"])

    def test_weak_ciphers_and_macs(self):
        found = ha.check_sshd(GOOD_SSHD + "Ciphers aes128-cbc,aes256-gcm@openssh.com\nMACs hmac-md5,hmac-sha2-256-etm@openssh.com\n")
        self.assertEqual(ids(found), ["SSH-008", "SSH-009"])

    def test_good_ciphers_are_clean(self):
        text = GOOD_SSHD + "Ciphers chacha20-poly1305@openssh.com,aes256-gcm@openssh.com\nMACs hmac-sha2-512-etm@openssh.com\n"
        self.assertEqual(ha.check_sshd(text), [])

    def test_allow_list_rules(self):
        self.assertEqual(ids(ha.check_sshd(GOOD_SSHD.replace("AllowGroups ssh-users\n", ""))), ["SSH-010"])
        self.assertEqual(ha.check_sshd(GOOD_SSHD.replace("AllowGroups ssh-users", "AllowUsers deploy")), [])

    def test_penalties_and_strict_modes(self):
        found = ha.check_sshd(GOOD_SSHD + "PerSourcePenalties no\nStrictModes no\n")
        self.assertEqual(ids(found), ["SSH-012", "SSH-013"])

    def test_keepalive(self):
        text = GOOD_SSHD.replace("ClientAliveCountMax 2", "ClientAliveCountMax 10")
        self.assertEqual(ids(ha.check_sshd(text)), ["SSH-014"])

    def test_finding_fields(self):
        finding = ha.check_sshd(GOOD_SSHD.replace("PermitRootLogin no", "PermitRootLogin yes"), "my_sshd")[0]
        self.assertEqual(finding.target, "my_sshd")
        self.assertEqual(finding.fix, "PermitRootLogin no")


class SysctlTests(unittest.TestCase):
    def good(self) -> str:
        return "\n".join(f"{key} = {expected}" for _, key, _, expected, _, _ in ha.SYSCTL_POLICY)

    def test_policy_values_pass(self):
        self.assertEqual(ha.check_sysctl(self.good()), [])

    def test_missing_keys_are_reported(self):
        found = ha.check_sysctl("")
        self.assertEqual(len(found), len(ha.SYSCTL_POLICY))
        self.assertTrue(all("not set" in f.message for f in found))

    def test_wrong_value(self):
        text = self.good().replace("kernel.randomize_va_space = 2", "kernel.randomize_va_space = 1")
        found = ha.check_sysctl(text)
        self.assertEqual([(f.rule, f.severity) for f in found], [("SYS-003", "high")])
        self.assertIn("kernel.randomize_va_space = 1", found[0].message)

    def test_at_least_rules_accept_higher_values(self):
        text = self.good().replace("kernel.kptr_restrict = 1", "kernel.kptr_restrict = 2")
        self.assertEqual(ha.check_sysctl(text), [])

    def test_non_number_value(self):
        text = self.good().replace("fs.suid_dumpable = 0", "fs.suid_dumpable = many")
        self.assertEqual(ids(ha.check_sysctl(text)), ["SYS-007"])

    def test_ip_forward_enabled(self):
        text = self.good().replace("net.ipv4.ip_forward = 0", "net.ipv4.ip_forward = 1")
        self.assertEqual(ids(ha.check_sysctl(text)), ["SYS-014"])

    def test_policy_ids_are_unique(self):
        names = [row[0] for row in ha.SYSCTL_POLICY]
        self.assertEqual(len(names), len(set(names)))


HARD_UNIT = """[Service]
ExecStart=/usr/bin/demo
User=demo
UMask=0077
NoNewPrivileges=yes
ProtectSystem=strict
ProtectHome=yes
PrivateTmp=yes
PrivateDevices=yes
ProtectKernelTunables=yes
ProtectKernelModules=yes
ProtectKernelLogs=yes
ProtectControlGroups=yes
LockPersonality=yes
RestrictRealtime=yes
RestrictSUIDSGID=yes
MemoryDenyWriteExecute=yes
RestrictNamespaces=yes
RestrictAddressFamilies=AF_UNIX
CapabilityBoundingSet=CAP_NET_BIND_SERVICE
SystemCallArchitectures=native
SystemCallFilter=@system-service
"""


class UnitTests(unittest.TestCase):
    def test_hard_unit_is_clean(self):
        self.assertEqual(ha.check_unit(HARD_UNIT), [])

    def test_empty_service_reports_every_rule(self):
        found = ha.check_unit("[Service]\nExecStart=/bin/true\n")
        self.assertEqual(len(found), 20)

    def test_root_without_dynamic_user(self):
        found = ha.check_unit(HARD_UNIT.replace("User=demo\n", ""))
        self.assertEqual([(f.rule, f.severity) for f in found], [("UNIT-006", "high")])

    def test_dynamic_user_replaces_user(self):
        text = HARD_UNIT.replace("User=demo", "DynamicUser=yes")
        self.assertEqual(ha.check_unit(text), [])

    def test_bounding_set_rules(self):
        for value in ("~CAP_SYS_MODULE", "CAP_SYS_ADMIN CAP_CHOWN"):
            text = HARD_UNIT.replace("CAP_NET_BIND_SERVICE", value)
            self.assertEqual(ids(ha.check_unit(text)), ["UNIT-007"], value)
        self.assertEqual(ids(ha.check_unit(HARD_UNIT.replace("CapabilityBoundingSet=CAP_NET_BIND_SERVICE\n", ""))), ["UNIT-007"])

    def test_protect_system_full_is_not_enough(self):
        self.assertEqual(ids(ha.check_unit(HARD_UNIT.replace("ProtectSystem=strict", "ProtectSystem=full"))), ["UNIT-002"])

    def test_boolean_values_in_any_form(self):
        text = HARD_UNIT.replace("PrivateTmp=yes", "PrivateTmp=true").replace("NoNewPrivileges=yes", "NoNewPrivileges=1")
        self.assertEqual(ha.check_unit(text), [])

    def test_no_new_privileges_is_high(self):
        found = ha.check_unit(HARD_UNIT.replace("NoNewPrivileges=yes\n", ""))
        self.assertEqual([(f.rule, f.severity) for f in found], [("UNIT-001", "high")])

    def test_protect_home_values(self):
        for value in ("read-only", "tmpfs", "true"):
            self.assertEqual(ha.check_unit(HARD_UNIT.replace("ProtectHome=yes", f"ProtectHome={value}")), [], value)
        self.assertEqual(ids(ha.check_unit(HARD_UNIT.replace("ProtectHome=yes\n", ""))), ["UNIT-003"])

    def test_system_call_filter_needs_the_allow_list(self):
        text = HARD_UNIT.replace("SystemCallFilter=@system-service", "SystemCallFilter=~@mount")
        self.assertEqual(ids(ha.check_unit(text)), ["UNIT-009"])

    def test_umask_values(self):
        self.assertEqual(ha.check_unit(HARD_UNIT.replace("UMask=0077", "UMask=0027")), [])
        self.assertEqual(ids(ha.check_unit(HARD_UNIT.replace("UMask=0077", "UMask=0022"))), ["UNIT-020"])

    def test_settings_outside_service_are_ignored(self):
        text = "[Unit]\nNoNewPrivileges=yes\n" + HARD_UNIT.replace("NoNewPrivileges=yes\n", "")
        self.assertEqual(ids(ha.check_unit(text)), ["UNIT-001"])


class ReportTests(unittest.TestCase):
    def test_report_shape(self):
        findings = ha.check_sshd("") + ha.check_unit("[Service]\n")
        data = json.loads(ha.render_report(findings))
        self.assertEqual(data["tool"], "hardaudit")
        self.assertEqual(data["summary"]["total"], len(findings))
        self.assertEqual(set(data["findings"][0]), {"rule", "severity", "target", "message", "fix"})

    def test_report_is_sorted_by_severity(self):
        data = json.loads(ha.render_report(ha.check_sshd("") + ha.check_unit("[Service]\n")))
        ranks = [ha.SEVERITY_RANK[f["severity"]] for f in data["findings"]]
        self.assertEqual(ranks, sorted(ranks))

    def test_empty_report(self):
        data = json.loads(ha.render_report([]))
        self.assertEqual(data["summary"], {"critical": 0, "high": 0, "medium": 0, "low": 0, "total": 0})


class CommandLineTests(unittest.TestCase):
    def setUp(self):
        self.folder = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.folder, ignore_errors=True)

    def run_main(self, *args):
        with contextlib.redirect_stdout(io.StringIO()) as out, contextlib.redirect_stderr(io.StringIO()):
            code = ha.main(["hardaudit.py", *args])
        return code, out.getvalue()

    def test_exit_code_follows_findings(self):
        bad = self.folder / "sshd_config"
        bad.write_text("PermitRootLogin yes\n")
        code, out = self.run_main("--sshd", str(bad))
        self.assertEqual(code, 1)
        self.assertGreater(json.loads(out)["summary"]["total"], 0)
        good = self.folder / "good_sshd"
        good.write_text(GOOD_SSHD)
        self.assertEqual(self.run_main("--sshd", str(good))[0], 0)

    def test_fail_on_threshold(self):
        path = self.folder / "sshd_config"
        path.write_text(GOOD_SSHD + "X11Forwarding yes\n")
        self.assertEqual(self.run_main("--sshd", str(path))[0], 1)
        self.assertEqual(self.run_main("--sshd", str(path), "--fail-on", "high")[0], 0)

    def test_usage_and_read_errors(self):
        self.assertEqual(self.run_main("--bogus")[0], 2)
        self.assertEqual(self.run_main("--sshd", str(self.folder / "missing"))[0], 2)


class FixtureTests(unittest.TestCase):
    def test_sshd_fixture_passes(self):
        text = (FIXTURES / "sshd_config").read_text()
        self.assertEqual([(f.rule, f.message) for f in ha.check_sshd(text)], [])

    def test_sysctl_fixture_passes(self):
        text = (FIXTURES / "sysctl.dump").read_text()
        self.assertEqual([(f.rule, f.message) for f in ha.check_sysctl(text)], [])

    def test_unit_fixture_passes(self):
        text = (FIXTURES / "demo.service").read_text()
        self.assertEqual([(f.rule, f.message) for f in ha.check_unit(text)], [])

    def test_command_line_on_all_fixtures(self):
        with contextlib.redirect_stdout(io.StringIO()) as out:
            code = ha.main([
                "hardaudit.py", "--sshd", str(FIXTURES / "sshd_config"),
                "--sysctl", str(FIXTURES / "sysctl.dump"), "--unit", str(FIXTURES / "demo.service"),
            ])
        self.assertEqual(json.loads(out.getvalue())["summary"]["total"], 0)
        self.assertEqual(code, 0)


class SystemdAnalyzeTests(unittest.TestCase):
    def analyze(self, source: str) -> subprocess.CompletedProcess:
        if shutil.which("systemd-analyze") is None:
            self.skipTest("systemd-analyze is not installed")
        folder = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, folder, ignore_errors=True)
        unit = folder / "demo.service"
        unit.write_text(source)
        result = subprocess.run(
            ["systemd-analyze", "security", "--offline=true", "--threshold=20", str(unit)],
            capture_output=True, text=True, timeout=60, check=False,
        )
        if "Overall exposure level" not in result.stdout:
            self.skipTest("systemd-analyze security --offline is not supported here")
        return result

    def test_hardened_fixture_is_below_the_threshold(self):
        result = self.analyze((FIXTURES / "demo.service").read_text())
        self.assertEqual(result.returncode, 0, result.stdout[-300:])

    def test_bare_unit_is_above_the_threshold(self):
        result = self.analyze("[Service]\nExecStart=/bin/true\n")
        self.assertNotEqual(result.returncode, 0)


if __name__ == "__main__":
    unittest.main()
