import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from logwatch.detectors import (detect_brute_force, detect_log_cleared, detect_new_sudo_user,
                                detect_odd_hour_login, run_all)
from logwatch.models import Config, Event
from logwatch.parsers import load_events

FIXTURES = Path(__file__).resolve().parent.parent / "fixtures"
T0 = datetime(2026, 12, 11, 10, 0, 0, tzinfo=timezone.utc)


def failed(seconds, user="root", ip="203.0.113.9", line=1):
    return Event(T0 + timedelta(seconds=seconds), "web01", "auth", "ssh_failed", line, {"user": user, "ip": ip})


def accepted(seconds, user="root", ip="203.0.113.9", hour=None):
    when = T0 + timedelta(seconds=seconds)
    if hour is not None:
        when = when.replace(hour=hour)
    return Event(when, "web01", "auth", "ssh_accepted", 99, {"user": user, "ip": ip, "method": "password"})


def command(text, user="dave", source="auth", line=5):
    return Event(T0, "web01", source, "command", line, {"user": user, "target": "root", "command": text})


def group_add(user, group, source="auth", line=1):
    return Event(T0, "web01", source, "group_add", line, {"user": user, "group": group})


class BruteForceTests(unittest.TestCase):
    config = Config()

    def test_threshold_is_inclusive(self):
        four = [failed(i * 10, line=i) for i in range(4)]
        five = [failed(i * 10, line=i) for i in range(5)]
        self.assertEqual(detect_brute_force(four, self.config), [])
        self.assertEqual(len(detect_brute_force(five, self.config)), 1)

    def test_slow_attempts_outside_the_window_do_not_count(self):
        slow = [failed(i * 100, line=i) for i in range(6)]
        self.assertEqual(detect_brute_force(slow, self.config), [])
        self.assertEqual(len(detect_brute_force(slow, Config(window_seconds=600))), 1)

    def test_addresses_are_counted_separately(self):
        mixed = [failed(i, ip="203.0.113.1" if i % 2 else "203.0.113.2") for i in range(8)]
        self.assertEqual(detect_brute_force(mixed, self.config), [])

    def test_single_user_is_password_guessing(self):
        finding = detect_brute_force([failed(i) for i in range(6)], self.config)[0]
        self.assertEqual(finding.technique, "T1110.001")
        self.assertEqual(finding.severity, "medium")
        self.assertEqual((finding.rule, finding.subject), ("brute_force", "203.0.113.9"))
        self.assertEqual(finding.details["failures"], 6)
        self.assertEqual(finding.details["users"], ["root"])

    def test_many_users_is_password_spraying(self):
        events = [failed(i, user=name) for i, name in enumerate(["a", "b", "c", "a", "b"])]
        self.assertEqual(detect_brute_force(events, self.config)[0].technique, "T1110.003")

    def test_success_after_failures_raises_severity(self):
        events = [failed(i) for i in range(5)] + [accepted(60)]
        finding = detect_brute_force(events, self.config)[0]
        self.assertTrue(finding.details["succeeded"])
        self.assertEqual(finding.severity, "high")

    def test_success_from_another_address_does_not(self):
        events = [failed(i) for i in range(5)] + [accepted(60, ip="198.51.100.1")]
        self.assertFalse(detect_brute_force(events, self.config)[0].details["succeeded"])

    def test_late_success_is_ignored(self):
        events = [failed(i) for i in range(5)] + [accepted(5000)]
        self.assertFalse(detect_brute_force(events, self.config)[0].details["succeeded"])

    def test_evidence_lists_the_failing_lines(self):
        events = [failed(i, line=10 + i) for i in range(5)]
        finding = detect_brute_force(events, self.config)[0]
        self.assertEqual(finding.evidence, tuple(("auth", 10 + i) for i in range(5)))

    def test_custom_threshold(self):
        events = [failed(i) for i in range(3)]
        self.assertEqual(len(detect_brute_force(events, Config(failed_threshold=3))), 1)


class NewSudoUserTests(unittest.TestCase):
    def test_sudo_group_is_flagged(self):
        finding = detect_new_sudo_user([group_add("erin", "sudo")], Config())[0]
        self.assertEqual((finding.rule, finding.subject, finding.severity), ("new_sudo_user", "erin", "high"))
        self.assertEqual(finding.technique, "T1098")

    def test_other_groups_are_ignored(self):
        self.assertEqual(detect_new_sudo_user([group_add("alice", "docker")], Config()), [])

    def test_wheel_and_admin_are_configurable(self):
        self.assertEqual(len(detect_new_sudo_user([group_add("a", "wheel")], Config())), 1)
        self.assertEqual(detect_new_sudo_user([group_add("a", "ops")], Config()), [])
        self.assertEqual(len(detect_new_sudo_user([group_add("a", "ops")], Config(sudo_groups=("ops",)))), 1)

    def test_new_account_uses_the_account_creation_technique(self):
        created = Event(T0, "web01", "auth", "user_added", 1, {"user": "erin"})
        finding = detect_new_sudo_user([created, group_add("erin", "sudo")], Config())[0]
        self.assertEqual(finding.technique, "T1136.001")
        self.assertTrue(finding.details["new_account"])

    def test_auth_and_audit_lines_make_one_finding(self):
        events = [group_add("erin", "sudo", "auth", 4), group_add("erin", "sudo", "audit", 2)]
        findings = detect_new_sudo_user(events, Config())
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].evidence, (("auth", 4), ("audit", 2)))


class OddHourTests(unittest.TestCase):
    def test_hours_outside_the_window(self):
        for hour, expected in ((3, 1), (6, 1), (7, 0), (12, 0), (18, 0), (19, 1), (23, 1)):
            with self.subTest(hour=hour):
                self.assertEqual(len(detect_odd_hour_login([accepted(0, hour=hour)], Config())), expected)

    def test_fields(self):
        finding = detect_odd_hour_login([accepted(0, user="bob", hour=3)], Config())[0]
        self.assertEqual((finding.rule, finding.technique, finding.subject), ("odd_hour_login", "T1078", "bob"))
        self.assertEqual(finding.details, {"ip": "203.0.113.9", "hour": 3})

    def test_failed_logins_are_not_logins(self):
        self.assertEqual(detect_odd_hour_login([failed(0)], Config()), [])

    def test_hour_in_the_timestamp_offset_is_used(self):
        local = Event(datetime(2026, 12, 11, 2, 0, tzinfo=timezone(timedelta(hours=2))), "h", "auth", "ssh_accepted", 1,
                      {"user": "u", "ip": "192.0.2.1", "method": "password"})
        self.assertEqual(detect_odd_hour_login([local], Config())[0].details["hour"], 2)

    def test_custom_working_hours(self):
        self.assertEqual(detect_odd_hour_login([accepted(0, hour=20)], Config(work_end_hour=22)), [])


class LogClearedTests(unittest.TestCase):
    def test_clearing_commands(self):
        for text in ("/usr/bin/journalctl --vacuum-time=1s", "journalctl --vacuum-size=1M", "truncate -s 0 /var/log/auth.log",
                     "shred -u /var/log/syslog", "rm -f /var/log/auth.log", "echo > /var/log/wtmp"):
            with self.subTest(text=text):
                self.assertEqual(len(detect_log_cleared([command(text)], Config())), 1)

    def test_harmless_commands(self):
        for text in ("tail -n 50 /var/log/syslog", "journalctl -u nginx", "ls /var/log", "rm -f /tmp/cache"):
            with self.subTest(text=text):
                self.assertEqual(detect_log_cleared([command(text)], Config()), [])

    def test_fields(self):
        finding = detect_log_cleared([command("truncate -s 0 /var/log/auth.log")], Config())[0]
        self.assertEqual((finding.rule, finding.technique, finding.severity), ("log_cleared", "T1070.002", "critical"))
        self.assertEqual(finding.subject, "dave")

    def test_one_finding_for_each_user(self):
        events = [command("truncate -s 0 /var/log/a", line=1), command("rm /var/log/b", line=2, source="audit"),
                  command("rm /var/log/c", user="erin", line=3)]
        findings = detect_log_cleared(events, Config())
        self.assertEqual(sorted(f.subject for f in findings), ["dave", "erin"])
        dave = [f for f in findings if f.subject == "dave"][0]
        self.assertEqual(dave.evidence, (("auth", 1), ("audit", 2)))


class FixtureScenarioTests(unittest.TestCase):
    def setUp(self):
        events = load_events(FIXTURES / "auth.log", FIXTURES / "audit.log")
        self.findings = run_all(events)

    def test_expected_findings(self):
        summary = sorted((f.rule, f.subject, f.technique) for f in self.findings)
        self.assertEqual(summary, [
            ("brute_force", "198.51.100.77", "T1110.003"),
            ("brute_force", "203.0.113.50", "T1110.001"),
            ("log_cleared", "dave", "T1070.002"),
            ("new_sudo_user", "erin", "T1136.001"),
            ("odd_hour_login", "bob", "T1078"),
        ])

    def test_findings_are_sorted_by_time(self):
        times = [f.time for f in self.findings]
        self.assertEqual(times, sorted(times))

    def test_spray_ends_in_a_successful_login(self):
        spray = [f for f in self.findings if f.subject == "198.51.100.77"][0]
        self.assertTrue(spray.details["succeeded"])
        self.assertEqual(spray.severity, "high")

    def test_new_sudo_user_has_evidence_from_both_logs(self):
        erin = [f for f in self.findings if f.rule == "new_sudo_user"][0]
        self.assertEqual({source for source, _ in erin.evidence}, {"auth", "audit"})

    def test_log_clearing_combines_sudo_and_audit_lines(self):
        cleared = [f for f in self.findings if f.rule == "log_cleared"][0]
        self.assertEqual(len(cleared.evidence), 2)
        self.assertEqual(len(cleared.details["commands"]), 2)

    def test_normal_activity_is_quiet(self):
        subjects = {f.subject for f in self.findings}
        self.assertNotIn("alice", subjects)
        self.assertNotIn("192.0.2.10", subjects)


if __name__ == "__main__":
    unittest.main()
