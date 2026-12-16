import io
import logging
import os
import pickle
import random
import tempfile
import unittest
from contextlib import redirect_stderr

from secretscan import (
    RedactingFilter,
    Secret,
    load_secret,
    parse_allowlist,
    redact_text,
    scan_paths,
    scan_text,
    shannon_entropy,
)
from secretscan.cli import main


def aws_key():
    return "AKIA" + "IOSFODNN7" + "EXAMPLE"


def github_token():
    return "ghp_" + "a1B2c3D4" * 4 + "e5F6"


def key_header():
    return "-----BEGIN " + "RSA PRIVATE KEY-----"


def random_token(length=40, seed=7):
    rng = random.Random(seed)
    alphabet = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/"
    return "".join(rng.choice(alphabet) for _ in range(length))


def password_line(value="correct-horse-staple"):
    return "pass" + 'word = "' + value + '"'


class EntropyTests(unittest.TestCase):
    def test_empty_string_is_zero(self):
        self.assertEqual(shannon_entropy(""), 0.0)

    def test_one_symbol_is_zero(self):
        self.assertEqual(shannon_entropy("aaaaaaaa"), 0.0)

    def test_two_equal_symbols_is_one_bit(self):
        self.assertAlmostEqual(shannon_entropy("abab"), 1.0)

    def test_sixteen_distinct_symbols_is_four_bits(self):
        self.assertAlmostEqual(shannon_entropy("0123456789abcdef"), 4.0)

    def test_random_token_is_high(self):
        self.assertGreater(shannon_entropy(random_token()), 4.0)


class PatternTests(unittest.TestCase):
    def test_aws_key_with_line_number(self):
        findings = scan_text(f"first\nkey = {aws_key()}\n", "a.txt")
        self.assertEqual([(f.path, f.line, f.rule) for f in findings], [("a.txt", 2, "aws-access-key-id")])

    def test_github_token(self):
        findings = scan_text(f"export T={github_token()}", "env.sh")
        self.assertEqual([f.rule for f in findings], ["github-token"])

    def test_private_key_header(self):
        findings = scan_text(key_header() + "\nabc", "k.pem")
        self.assertEqual([(f.line, f.rule) for f in findings], [(1, "private-key-header")])

    def test_password_in_url(self):
        text = "db = " + "postgres://app:" + "s3cr3t-pw" + "@db.internal/app"
        self.assertEqual([f.rule for f in scan_text(text)], ["url-credentials"])

    def test_generic_assignment(self):
        self.assertEqual([f.rule for f in scan_text(password_line())], ["generic-assignment"])

    def test_placeholders_are_ignored(self):
        for value in ("${DB_PASSWORD}", "<your-password>", "changeme-please", "xxxxxxxxxxxx"):
            self.assertEqual(scan_text(password_line(value)), [], value)

    def test_preview_never_holds_the_full_secret(self):
        finding = scan_text(f"k={aws_key()}")[0]
        self.assertNotIn(aws_key(), finding.format())
        self.assertIn("20 chars", finding.preview)

    def test_clean_text_has_no_findings(self):
        text = "def add(a, b):\n    return a + b\nimport os\nvalue = os.environ['TOKEN']\n"
        self.assertEqual(scan_text(text), [])


class EntropyDetectionTests(unittest.TestCase):
    def test_high_entropy_string_is_found(self):
        findings = scan_text(f"blob: {random_token()}")
        self.assertEqual([f.rule for f in findings], ["high-entropy"])

    def test_threshold_is_a_parameter(self):
        self.assertEqual(scan_text(f"blob: {random_token()}", threshold=7.0), [])

    def test_long_plain_words_are_not_found(self):
        text = "name = SomeVeryLongDescriptiveClassNameForTheService"
        self.assertEqual(scan_text(text), [])

    def test_git_hash_is_not_found(self):
        self.assertEqual(scan_text("commit 3f786850e387550fdab836ed7e6dc881de23001b"), [])

    def test_a_pattern_match_is_not_reported_twice(self):
        self.assertEqual(len(scan_text(f"t={github_token()}")), 1)


class AllowlistTests(unittest.TestCase):
    def test_parse_kinds(self):
        allow = parse_allowlist("# note\n\npath:tests/*\nrule:high-entropy\ntext:EXAMPLE\n")
        self.assertEqual(allow.paths, ("tests/*",))
        self.assertEqual(allow.rules, frozenset({"high-entropy"}))
        self.assertEqual(allow.texts, ("EXAMPLE",))

    def test_parse_rejects_bad_lines(self):
        for bad in ("nonsense", "color:red", "path:"):
            with self.assertRaises(ValueError, msg=bad):
                parse_allowlist(bad)

    def test_path_rule(self):
        allow = parse_allowlist("path:docs/*")
        self.assertEqual(scan_text(f"k={aws_key()}", "docs/a.md", allow), [])
        self.assertEqual(len(scan_text(f"k={aws_key()}", "src/a.py", allow)), 1)

    def test_rule_and_text_rules(self):
        line = f"k={aws_key()}  # demo"
        self.assertEqual(scan_text(line, allow=parse_allowlist("rule:aws-access-key-id")), [])
        self.assertEqual(scan_text(line, allow=parse_allowlist("text:# demo")), [])

    def test_inline_marker(self):
        self.assertEqual(scan_text(f"k={aws_key()}  # secretscan:ignore"), [])


class FileScanTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = self.tmp.name

    def write(self, rel, data, mode="w"):
        full = os.path.join(self.root, rel)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, mode) as handle:
            handle.write(data)
        return full

    def test_walks_folders_in_sorted_order_and_skips_git(self):
        self.write("b/two.txt", f"k={aws_key()}\n")
        self.write("a/one.txt", f"\nk={aws_key()}\n")
        self.write(".git/config", f"k={aws_key()}\n")
        found = scan_paths([self.root])
        self.assertEqual([(f.path, f.line) for f in found], [("a/one.txt", 2), ("b/two.txt", 1)])

    def test_skips_binary_and_large_files(self):
        self.write("bin.dat", b"\0\0" + aws_key().encode(), mode="wb")
        self.write("big.txt", ("x" * 1_048_577), mode="w")
        self.assertEqual(scan_paths([self.root]), [])

    def test_single_file_path(self):
        full = self.write("only.txt", f"k={aws_key()}\n")
        self.assertEqual([f.path for f in scan_paths([full])], ["only.txt"])


class CliTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = self.tmp.name

    def write(self, name, text):
        full = os.path.join(self.root, name)
        with open(full, "w") as handle:
            handle.write(text)
        return full

    def run_cli(self, *args):
        out = io.StringIO()
        with redirect_stderr(io.StringIO()):
            code = main(list(args), out=out)
        return code, out.getvalue()

    def test_exit_code_one_with_findings(self):
        self.write("a.txt", f"k={aws_key()}\n")
        code, output = self.run_cli(self.root)
        self.assertEqual(code, 1)
        self.assertIn("a.txt:1: aws-access-key-id:", output)
        self.assertIn("1 finding(s)", output)
        self.assertNotIn(aws_key(), output)

    def test_exit_code_zero_when_clean(self):
        self.write("a.txt", "nothing here\n")
        code, output = self.run_cli(self.root)
        self.assertEqual(code, 0)
        self.assertIn("0 finding(s)", output)

    def test_allowlist_file(self):
        self.write("a.txt", f"k={aws_key()}\n")
        allow = self.write("allow.txt", "rule:aws-access-key-id\n")
        self.assertEqual(self.run_cli("--allowlist", allow, self.root)[0], 0)

    def test_usage_errors_exit_two(self):
        self.assertEqual(self.run_cli("--allowlist", "/nonexistent/file", self.root)[0], 2)
        self.assertEqual(self.run_cli()[0], 2)
        bad = self.write("bad.txt", "color:red\n")
        self.assertEqual(self.run_cli("--allowlist", bad, self.root)[0], 2)


class RedactTests(unittest.TestCase):
    def test_known_formats_are_replaced(self):
        text = f"key {aws_key()} and {github_token()}"
        self.assertEqual(redact_text(text), "key [REDACTED] and [REDACTED]")

    def test_url_password_only(self):
        url = "postgres://app:" + "s3cr3t-pw" + "@db/app"
        self.assertEqual(redact_text(f"connect {url}"), "connect postgres://app:[REDACTED]@db/app")

    def test_key_value_forms(self):
        self.assertEqual(redact_text("login password=hunter2 ok"), "login password=[REDACTED] ok")
        self.assertEqual(redact_text('{"token": "abc"}'), '{"token": "[REDACTED]"}')
        self.assertEqual(redact_text("api_key: abc123, next"), "api_key: [REDACTED], next")

    def test_authorization_header(self):
        out = redact_text("Authorization: Bearer " + "abcdefghijklmnop1234")
        self.assertNotIn("abcdefghijklmnop1234", out)

    def test_text_without_secrets_is_unchanged(self):
        text = "user 42 logged in from 10.0.0.1"
        self.assertEqual(redact_text(text), text)

    def test_redaction_is_idempotent(self):
        once = redact_text("password=hunter2")
        self.assertEqual(redact_text(once), once)


class FilterTests(unittest.TestCase):
    def make_logger(self):
        stream = io.StringIO()
        handler = logging.StreamHandler(stream)
        handler.setFormatter(logging.Formatter("%(levelname)s %(message)s"))
        handler.addFilter(RedactingFilter())
        logger = logging.getLogger(f"secretscan-test-{id(stream)}")
        logger.setLevel(logging.DEBUG)
        logger.propagate = False
        logger.addHandler(handler)
        return logger, stream

    def test_message_is_redacted(self):
        logger, stream = self.make_logger()
        logger.info("login ok token=%s", "abc123")
        self.assertEqual(stream.getvalue(), "INFO login ok token=[REDACTED]\n")

    def test_args_with_secret_formats_are_redacted(self):
        logger, stream = self.make_logger()
        logger.warning("key %s used", aws_key())
        self.assertNotIn(aws_key(), stream.getvalue())

    def test_exception_text_is_redacted(self):
        logger, stream = self.make_logger()
        try:
            raise RuntimeError("failed with password=hunter2")
        except RuntimeError:
            logger.exception("boom")
        self.assertNotIn("hunter2", stream.getvalue())
        self.assertIn("RuntimeError", stream.getvalue())

    def test_plain_messages_pass(self):
        logger, stream = self.make_logger()
        logger.info("user %d ready", 7)
        self.assertEqual(stream.getvalue(), "INFO user 7 ready\n")


class SecretTests(unittest.TestCase):
    def test_str_repr_and_format_are_masked(self):
        secret = Secret("hunter2")
        for text in (str(secret), repr(secret), f"{secret}", "%s" % secret, f"{[secret]}"):
            self.assertNotIn("hunter2", text)

    def test_reveal(self):
        self.assertEqual(Secret("hunter2").reveal(), "hunter2")

    def test_equality_and_hash(self):
        self.assertEqual(Secret("a"), Secret("a"))
        self.assertNotEqual(Secret("a"), Secret("b"))
        self.assertNotEqual(Secret("a"), "a")
        with self.assertRaises(TypeError):
            hash(Secret("a"))

    def test_pickle_is_blocked(self):
        with self.assertRaises(TypeError):
            pickle.dumps(Secret("a"))


class LoadSecretTests(unittest.TestCase):
    def test_reads_environment_variable(self):
        self.assertEqual(load_secret("DB_PASSWORD", {"DB_PASSWORD": "pw"}).reveal(), "pw")

    def test_file_wins_and_trailing_newline_is_removed(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "db")
            with open(path, "w") as handle:
                handle.write("from-file\n")
            env = {"DB_PASSWORD": "from-env", "DB_PASSWORD_FILE": path}
            self.assertEqual(load_secret("DB_PASSWORD", env).reveal(), "from-file")

    def test_missing_secret(self):
        with self.assertRaises(LookupError) as ctx:
            load_secret("NOPE", {})
        self.assertIn("NOPE", str(ctx.exception))

    def test_empty_secret(self):
        with self.assertRaises(ValueError):
            load_secret("X", {"X": ""})

    def test_missing_file_is_an_error(self):
        with self.assertRaises(OSError):
            load_secret("X", {"X_FILE": "/nonexistent/secret"})

    def test_default_environment(self):
        os.environ["SECRETSCAN_TEST_VALUE"] = "v"
        self.addCleanup(os.environ.pop, "SECRETSCAN_TEST_VALUE")
        self.assertEqual(load_secret("SECRETSCAN_TEST_VALUE").reveal(), "v")


if __name__ == "__main__":
    unittest.main()
