import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from logwatch.parsers import load_events, parse_audit_line, parse_auth_line

FIXTURES = Path(__file__).resolve().parent.parent / "fixtures"
PREFIX = "2026-12-11T02:14:07+00:00 web01 "


class AuthParserTests(unittest.TestCase):
    def test_failed_password(self):
        event = parse_auth_line(PREFIX + "sshd[2500]: Failed password for root from 203.0.113.50 port 41000 ssh2", 6)
        self.assertEqual(event.kind, "ssh_failed")
        self.assertEqual((event.fields["user"], event.fields["ip"]), ("root", "203.0.113.50"))
        self.assertEqual((event.host, event.source, event.line_no), ("web01", "auth", 6))
        self.assertEqual(event.time, datetime(2026, 12, 11, 2, 14, 7, tzinfo=timezone.utc))

    def test_failed_password_for_invalid_user(self):
        event = parse_auth_line(PREFIX + "sshd[1]: Failed password for invalid user admin from 203.0.113.50 port 1 ssh2", 1)
        self.assertEqual(event.fields["user"], "admin")

    def test_accepted(self):
        event = parse_auth_line(PREFIX + "sshd[1]: Accepted publickey for bob from 192.0.2.44 port 5 ssh2: ED25519 SHA256:X", 1)
        self.assertEqual(event.kind, "ssh_accepted")
        self.assertEqual((event.fields["user"], event.fields["ip"], event.fields["method"]), ("bob", "192.0.2.44", "publickey"))

    def test_sudo_command(self):
        event = parse_auth_line(PREFIX + "sudo: dave : TTY=pts/1 ; PWD=/home/dave ; USER=root ; COMMAND=/usr/bin/journalctl --vacuum-time=1s", 1)
        self.assertEqual(event.kind, "command")
        self.assertEqual(event.fields["user"], "dave")
        self.assertEqual(event.fields["target"], "root")
        self.assertEqual(event.fields["command"], "/usr/bin/journalctl --vacuum-time=1s")

    def test_group_add_and_user_add(self):
        group = parse_auth_line(PREFIX + "usermod[2]: add 'erin' to group 'sudo'", 1)
        self.assertEqual((group.kind, group.fields["user"], group.fields["group"]), ("group_add", "erin", "sudo"))
        user = parse_auth_line(PREFIX + "useradd[3]: new user: name=erin, UID=1003, GID=1003, home=/home/erin, shell=/bin/bash", 2)
        self.assertEqual((user.kind, user.fields["user"]), ("user_added", "erin"))

    def test_unknown_and_broken_lines_are_skipped(self):
        self.assertIsNone(parse_auth_line(PREFIX + "CRON[9]: session opened", 1))
        self.assertIsNone(parse_auth_line("not a log line", 1))
        self.assertIsNone(parse_auth_line("yesterday web01 sshd[1]: Failed password for a from 1.2.3.4 port 1 ssh2", 1))
        self.assertIsNone(parse_auth_line("", 1))


class AuditParserTests(unittest.TestCase):
    def test_user_cmd(self):
        line = ("type=USER_CMD msg=audit(1765556462.000:504): pid=2901 uid=1002 auid=1002 ses=7 "
                "msg='cwd=\"/home/dave\" cmd=\"truncate -s 0 /var/log/auth.log\" acct=\"dave\" exe=\"/usr/bin/sudo\" "
                "hostname=web01 res=success'")
        event = parse_audit_line(line, 4)
        self.assertEqual(event.kind, "command")
        self.assertEqual(event.fields["user"], "dave")
        self.assertEqual(event.fields["command"], "truncate -s 0 /var/log/auth.log")
        self.assertEqual((event.source, event.host, event.line_no), ("audit", "web01", 4))
        self.assertEqual(event.time, datetime.fromtimestamp(1765556462.0, tz=timezone.utc))

    def test_group_membership_change(self):
        line = ("type=USER_MGMT msg=audit(1765555512.000:502): pid=2811 uid=0 auid=1000 ses=4 "
                "msg='op=add-user-to-group acct=\"erin\" grp=\"sudo\" exe=\"/usr/sbin/usermod\" hostname=web01 res=success'")
        event = parse_audit_line(line, 1)
        self.assertEqual((event.kind, event.fields["user"], event.fields["group"]), ("group_add", "erin", "sudo"))

    def test_add_user(self):
        line = ("type=ADD_USER msg=audit(1765555510.000:501): pid=2810 uid=0 auid=1000 ses=4 "
                "msg='op=adding user acct=\"erin\" exe=\"/usr/sbin/useradd\" hostname=web01 res=success'")
        event = parse_audit_line(line, 1)
        self.assertEqual((event.kind, event.fields["user"]), ("user_added", "erin"))

    def test_other_types_and_noise_are_skipped(self):
        self.assertIsNone(parse_audit_line("type=CRED_ACQ msg=audit(1765555510.000:1): pid=1 uid=0 msg='op=PAM'", 1))
        self.assertIsNone(parse_audit_line("garbage", 1))


class LoadTests(unittest.TestCase):
    def test_fixtures_load_in_time_order(self):
        events = load_events(FIXTURES / "auth.log", FIXTURES / "audit.log")
        self.assertGreater(len(events), 25)
        self.assertEqual([e.time for e in events], sorted(e.time for e in events))
        self.assertEqual({e.source for e in events}, {"auth", "audit"})

    def test_one_source_is_enough(self):
        self.assertTrue(all(e.source == "auth" for e in load_events(FIXTURES / "auth.log")))
        self.assertEqual(load_events(), [])

    def test_blank_lines_are_ignored(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "auth.log"
            path.write_text("\n" + PREFIX + "sshd[1]: Failed password for a from 1.2.3.4 port 1 ssh2\n\n", encoding="utf-8")
            events = load_events(path)
            self.assertEqual([e.line_no for e in events], [2])


if __name__ == "__main__":
    unittest.main()
