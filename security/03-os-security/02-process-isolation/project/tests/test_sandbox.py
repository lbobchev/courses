import subprocess
import unittest
from pathlib import Path

BINARY = Path(__file__).resolve().parent.parent / "sandbox"
ZERO_MASK = "0000000000000000"


def run(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run([str(BINARY), *args], capture_output=True, text=True, timeout=20, check=False)


def status_of(result: subprocess.CompletedProcess) -> dict[str, str]:
    fields = {}
    for line in result.stdout.splitlines():
        key, sep, value = line.partition(":")
        if sep:
            fields[key.strip()] = value.strip()
    return fields


def own_status() -> dict[str, str]:
    fields = {}
    for line in Path("/proc/self/status").read_text().splitlines():
        key, sep, value = line.partition(":")
        if sep:
            fields[key.strip()] = value.strip()
    return fields


def userns_or_skip(case: unittest.TestCase, *flags: str) -> subprocess.CompletedProcess:
    result = run("--userns", *flags, "--", "cat", "/proc/self/status")
    if result.returncode == 125 and "userns:" in result.stderr:
        case.skipTest("user namespaces are not available: " + result.stderr.strip())
    return result


class BinaryTests(unittest.TestCase):
    def test_binary_exists(self):
        self.assertTrue(BINARY.exists(), "run make to build the sandbox binary")

    def test_exit_status_is_passed_through(self):
        self.assertEqual(run("--", "sh", "-c", "exit 7").returncode, 7)

    def test_missing_command_returns_127(self):
        result = run("--", "/nonexistent/program")
        self.assertEqual(result.returncode, 127)
        self.assertIn("exec", result.stderr)

    def test_usage_errors_return_125(self):
        self.assertEqual(run().returncode, 125)
        self.assertEqual(run("--bogus", "--", "true").returncode, 125)
        self.assertEqual(run("--no-new-privs").returncode, 125)

    def test_arguments_after_double_dash_are_not_options(self):
        result = run("--", "echo", "--userns")
        self.assertEqual(result.stdout.strip(), "--userns")


class NoNewPrivsTests(unittest.TestCase):
    def test_flag_is_set_in_the_command(self):
        fields = status_of(run("--no-new-privs", "--", "cat", "/proc/self/status"))
        self.assertEqual(fields.get("NoNewPrivs"), "1")

    def test_flag_is_inherited_by_grandchildren(self):
        result = run("--no-new-privs", "--", "sh", "-c", "sh -c 'grep NoNewPrivs /proc/self/status'")
        self.assertEqual(result.stdout.split()[-1], "1")

    def test_flag_is_off_without_the_option(self):
        if own_status().get("NoNewPrivs") != "0":
            self.skipTest("the test process already has no_new_privs")
        fields = status_of(run("--", "cat", "/proc/self/status"))
        self.assertEqual(fields.get("NoNewPrivs"), "0")

    def test_flag_does_not_change_this_process(self):
        before = own_status().get("NoNewPrivs")
        run("--no-new-privs", "--", "true")
        self.assertEqual(own_status().get("NoNewPrivs"), before)


class UserNamespaceTests(unittest.TestCase):
    def test_command_sees_uid_zero(self):
        result = run("--userns", "--", "id", "-u")
        if result.returncode == 125 and "userns:" in result.stderr:
            self.skipTest("user namespaces are not available")
        self.assertEqual(result.stdout.strip(), "0")

    def test_uid_map_has_one_entry(self):
        result = run("--userns", "--", "cat", "/proc/self/uid_map")
        if result.returncode == 125 and "userns:" in result.stderr:
            self.skipTest("user namespaces are not available")
        parts = result.stdout.split()
        self.assertEqual(parts[0], "0")
        self.assertEqual(parts[2], "1")

    def test_namespace_differs_from_the_parent(self):
        result = run("--userns", "--", "readlink", "/proc/self/ns/user")
        if result.returncode == 125 and "userns:" in result.stderr:
            self.skipTest("user namespaces are not available")
        parent = Path("/proc/self/ns/user").readlink().as_posix()
        self.assertNotEqual(result.stdout.strip(), parent)


class CapabilityTests(unittest.TestCase):
    def test_drop_caps_in_a_user_namespace_empties_all_sets(self):
        result = userns_or_skip(self, "--drop-caps")
        fields = status_of(result)
        self.assertEqual(fields["CapBnd"], ZERO_MASK)
        self.assertEqual(fields["CapEff"], ZERO_MASK)
        self.assertEqual(fields["CapPrm"], ZERO_MASK)

    def test_user_namespace_without_drop_keeps_capabilities_inside(self):
        result = userns_or_skip(self)
        self.assertNotEqual(status_of(result)["CapEff"], ZERO_MASK)

    def test_drop_caps_without_privilege_skips_or_succeeds(self):
        result = run("--drop-caps", "--", "cat", "/proc/self/status")
        self.assertEqual(result.returncode, 0)
        bound = status_of(result)["CapBnd"]
        if "skip:" in result.stderr:
            self.assertEqual(bound, own_status()["CapBnd"])
        else:
            self.assertEqual(bound, ZERO_MASK)

    def test_strict_mode_fails_when_the_drop_is_refused(self):
        result = run("--drop-caps", "--strict", "--", "true")
        if result.returncode == 0:
            self.skipTest("this process may drop capabilities")
        self.assertEqual(result.returncode, 125)
        self.assertIn("drop-caps", result.stderr)

    def test_all_options_together(self):
        result = userns_or_skip(self, "--drop-caps", "--no-new-privs")
        fields = status_of(result)
        self.assertEqual(fields["NoNewPrivs"], "1")
        self.assertEqual(fields["CapBnd"], ZERO_MASK)


if __name__ == "__main__":
    unittest.main()
