import json
import os
import shutil
import stat
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import permaudit as pa


def key_text() -> bytes:
    begin = "-----BEGIN " + "OPENSSH" + " PRIVATE KEY-----"
    end = "-----END " + "OPENSSH" + " PRIVATE KEY-----"
    return f"{begin}\nZXhhbXBsZS1ub3QtYS1yZWFsLWtleQ==\n{end}\n".encode()


class TreeCase(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.root, ignore_errors=True)
        os.chmod(self.root, 0o755)

    def make(self, name: str, mode: int, data: bytes = b"x") -> Path:
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        os.chmod(path, mode)
        if stat.S_IMODE(os.lstat(path).st_mode) != mode:
            self.skipTest("file system does not keep the mode bits")
        return path

    def make_dir(self, name: str, mode: int) -> Path:
        path = self.root / name
        path.mkdir(parents=True, exist_ok=True)
        os.chmod(path, mode)
        if stat.S_IMODE(os.lstat(path).st_mode) != mode:
            self.skipTest("file system does not keep the mode bits")
        return path

    def rules(self, **kwargs) -> dict[str, list[str]]:
        out: dict[str, list[str]] = {}
        for f in pa.audit_tree(self.root, **kwargs):
            out.setdefault(f.rule, []).append(f.path)
        return out


class ModeStringTests(unittest.TestCase):
    def test_plain_file(self):
        self.assertEqual(pa.mode_string(stat.S_IFREG | 0o644), "-rw-r--r--")

    def test_directory(self):
        self.assertEqual(pa.mode_string(stat.S_IFDIR | 0o755), "drwxr-xr-x")

    def test_setuid_with_and_without_execute(self):
        self.assertEqual(pa.mode_string(stat.S_IFREG | 0o4755), "-rwsr-xr-x")
        self.assertEqual(pa.mode_string(stat.S_IFREG | 0o4644), "-rwSr--r--")

    def test_setgid(self):
        self.assertEqual(pa.mode_string(stat.S_IFREG | 0o2755), "-rwxr-sr-x")
        self.assertEqual(pa.mode_string(stat.S_IFDIR | 0o2750), "drwxr-s---")

    def test_sticky(self):
        self.assertEqual(pa.mode_string(stat.S_IFDIR | 0o1777), "drwxrwxrwt")
        self.assertEqual(pa.mode_string(stat.S_IFDIR | 0o1770), "drwxrwx--T")

    def test_symlink(self):
        self.assertEqual(pa.mode_string(stat.S_IFLNK | 0o777), "lrwxrwxrwx")


class UmaskTests(unittest.TestCase):
    def test_apply_umask_file_and_directory(self):
        self.assertEqual(pa.apply_umask(0o666, 0o022), 0o644)
        self.assertEqual(pa.apply_umask(0o777, 0o022), 0o755)
        self.assertEqual(pa.apply_umask(0o666, 0o077), 0o600)

    def test_apply_umask_cannot_add_bits(self):
        self.assertEqual(pa.apply_umask(0o600, 0o000), 0o600)

    def test_apply_umask_keeps_only_permission_bits(self):
        self.assertEqual(pa.apply_umask(0o4777, 0o022), 0o4755)

    def test_safe_umask_has_no_findings(self):
        self.assertEqual(pa.umask_findings(0o077), [])

    def test_umask_022_reports_other_read_only(self):
        self.assertEqual([f.rule for f in pa.umask_findings(0o022)], ["PERM-007"])

    def test_umask_000_reports_both(self):
        self.assertEqual([f.rule for f in pa.umask_findings(0o000)], ["PERM-006", "PERM-007"])

    def test_umask_002_reports_group_write_and_other_read(self):
        self.assertEqual([f.rule for f in pa.umask_findings(0o002)], ["PERM-006", "PERM-007"])


class WorldWritableTests(TreeCase):
    def test_world_writable_file(self):
        self.make("data/open.txt", 0o666)
        self.make("data/closed.txt", 0o644)
        self.assertEqual(self.rules()["PERM-001"], ["data/open.txt"])

    def test_world_writable_directory_without_sticky(self):
        self.make_dir("shared", 0o777)
        self.assertEqual(self.rules()["PERM-002"], ["shared"])

    def test_sticky_directory_is_accepted(self):
        self.make_dir("tmp", 0o1777)
        self.assertNotIn("PERM-002", self.rules())

    def test_group_writable_is_not_world_writable(self):
        self.make("g.txt", 0o664)
        self.assertNotIn("PERM-001", self.rules())

    def test_symlink_is_not_followed(self):
        target = self.make("outside/real.txt", 0o666)
        inner = self.root / "inner"
        inner.mkdir()
        os.symlink(self.root / "outside", inner / "dirlink")
        os.symlink(target, inner / "filelink")
        found = self.rules()
        self.assertEqual(found["PERM-001"], ["outside/real.txt"])

    def test_report_paths_are_relative_and_sorted(self):
        self.make("b/two.txt", 0o666)
        self.make("a/one.txt", 0o666)
        paths = [f.path for f in pa.audit_tree(self.root) if f.rule == "PERM-001"]
        self.assertEqual(paths, ["a/one.txt", "b/two.txt"])


class SpecialBitTests(TreeCase):
    def test_setuid_file(self):
        self.make("bin/tool", 0o4755)
        self.assertEqual(self.rules()["PERM-003"], ["bin/tool"])

    def test_setuid_allowlist(self):
        self.make("bin/tool", 0o4755)
        self.assertNotIn("PERM-003", self.rules(setuid_allowlist={"bin/tool"}))

    def test_setgid_file(self):
        self.make("bin/wall", 0o2755)
        self.assertEqual(self.rules()["PERM-004"], ["bin/wall"])

    def test_setgid_directory_is_not_reported(self):
        self.make_dir("project", 0o2775)
        self.assertNotIn("PERM-004", self.rules())

    def test_plain_executable_is_clean(self):
        self.make("bin/ok", 0o755)
        self.assertEqual(self.rules(), {})


class PrivateKeyTests(TreeCase):
    def test_key_with_wide_mode(self):
        self.make("home/.ssh/deploy.pem", 0o644, key_text())
        found = pa.audit_tree(self.root)
        self.assertEqual([(f.rule, f.severity) for f in found], [("PERM-005", "critical")])

    def test_key_with_private_mode_is_clean(self):
        self.make("home/.ssh/deploy.pem", 0o600, key_text())
        self.assertEqual(self.rules(), {})

    def test_key_by_name(self):
        self.make("home/.ssh/id_ed25519", 0o640, b"opaque")
        self.assertEqual(self.rules()["PERM-005"], ["home/.ssh/id_ed25519"])

    def test_public_key_is_not_a_private_key(self):
        self.make("home/.ssh/id_ed25519.pub", 0o644, b"ssh-ed25519 AAAA example")
        self.assertEqual(self.rules(), {})

    def test_text_file_is_not_a_key(self):
        self.make("notes.txt", 0o644, b"hello")
        self.assertEqual(self.rules(), {})


class SudoersTests(unittest.TestCase):
    def test_nopasswd_all(self):
        found = pa.lint_sudoers("deploy ALL=(ALL) NOPASSWD: ALL\n")
        self.assertEqual([(f.rule, f.path) for f in found], [("SUDO-001", "line 1")])

    def test_password_required_is_clean(self):
        self.assertEqual(pa.lint_sudoers("%admin ALL=(ALL) ALL\n"), [])

    def test_nopasswd_for_one_command_is_clean(self):
        self.assertEqual(pa.lint_sudoers("backup ALL=(root) NOPASSWD: /usr/bin/rsync\n"), [])

    def test_wildcard_command(self):
        found = pa.lint_sudoers("ops ALL=(root) /usr/bin/vi /etc/app/*\n")
        self.assertEqual([f.rule for f in found], ["SUDO-002"])

    def test_comments_and_defaults_are_skipped(self):
        text = "# deploy ALL=(ALL) NOPASSWD: ALL\nDefaults env_reset\n\n"
        self.assertEqual(pa.lint_sudoers(text), [])

    def test_line_numbers(self):
        text = "Defaults env_reset\n\nops ALL=(root) NOPASSWD: ALL\n"
        self.assertEqual(pa.lint_sudoers(text)[0].path, "line 3")

    def test_passwd_tag_resets_nopasswd(self):
        text = "ops ALL=(root) NOPASSWD: /bin/true, PASSWD: ALL\n"
        self.assertEqual(pa.lint_sudoers(text), [])


class ReportTests(TreeCase):
    def test_report_json_shape(self):
        self.make("a.txt", 0o666)
        self.make("k/id_rsa", 0o644)
        data = json.loads(pa.render_report(pa.audit_tree(self.root)))
        self.assertEqual(data["summary"]["total"], 2)
        self.assertEqual(data["summary"]["critical"], 1)
        self.assertEqual(data["summary"]["high"], 1)
        self.assertEqual([f["rule"] for f in data["findings"]], ["PERM-005", "PERM-001"])
        self.assertEqual(set(data["findings"][0]), {"rule", "severity", "path", "detail"})

    def test_main_exit_codes(self):
        self.make("a.txt", 0o666)
        import contextlib
        import io

        with contextlib.redirect_stdout(io.StringIO()) as out:
            code = pa.main(["permaudit.py", str(self.root)])
        self.assertEqual(code, 1)
        self.assertEqual(json.loads(out.getvalue())["summary"]["total"], 1)
        os.chmod(self.root / "a.txt", 0o644)
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(pa.main(["permaudit.py", str(self.root)]), 0)

    def test_main_usage_error(self):
        import contextlib
        import io

        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(pa.main(["permaudit.py"]), 2)


if __name__ == "__main__":
    unittest.main()
