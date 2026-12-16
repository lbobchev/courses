import random
import sqlite3
import tempfile
import unittest
from pathlib import Path

import app
import pychecker

SAMPLE = Path(app.__file__).resolve()


class SampleIsCleanTests(unittest.TestCase):
    def test_checker_reports_nothing(self):
        found = [pychecker.format_finding(SAMPLE.name, f) for f in pychecker.check_file(SAMPLE)]
        self.assertEqual(found, [])


class CalcTests(unittest.TestCase):
    def test_arithmetic(self):
        self.assertEqual(app.calc("2+3*4"), 14)
        self.assertEqual(app.calc("-1 + 5"), 4)
        self.assertEqual(app.calc("7 // 2"), 3)
        self.assertEqual(app.calc("7 % 4"), 3)

    def test_rejects_code(self):
        for text in ["__import__('os').getcwd()", "open('x')", "[1]", "a", "1 if 1 else 2", "True + 1", "'a' * 3"]:
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    app.calc(text)

    def test_rejects_power_and_long_input(self):
        with self.assertRaises(ValueError):
            app.calc("2 ** 3")
        with self.assertRaises(ValueError):
            app.calc("1+" * 100 + "1")

    def test_rejects_division_by_zero(self):
        with self.assertRaises(ValueError):
            app.calc("1/0")


class RunReportTests(unittest.TestCase):
    def test_counts_lines_of_plain_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "a.txt"
            path.write_text("1\n2\n3\n")
            self.assertEqual(app.run_report(str(path)), 3)

    def test_shell_characters_are_data(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "a b; echo pwned.txt"
            path.write_text("1\n2\n")
            self.assertEqual(app.run_report(str(path)), 2)

    def test_name_with_leading_dash_is_data(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "-n"
            path.write_text("1\n")
            self.assertEqual(app.run_report(str(path)), 1)


class LoadSettingsTests(unittest.TestCase):
    def test_json_object(self):
        self.assertEqual(app.load_settings('{"a": 1}'), {"a": 1})

    def test_rejects_non_object_and_pickle_text(self):
        import pickle

        with self.assertRaises(ValueError):
            app.load_settings("[1, 2]")
        with self.assertRaises(ValueError):
            app.load_settings(pickle.dumps({"a": 1}).hex())


class FindUserTests(unittest.TestCase):
    def setUp(self):
        self.conn = sqlite3.connect(":memory:")
        self.addCleanup(self.conn.close)
        self.conn.execute("CREATE TABLE users (id INTEGER PRIMARY KEY, name TEXT)")
        self.conn.executemany("INSERT INTO users (name) VALUES (?)", [("alice",), ("bob",)])

    def test_finds_user(self):
        self.assertEqual(app.find_user(self.conn, "bob"), (2, "bob"))

    def test_quote_is_data(self):
        self.assertIsNone(app.find_user(self.conn, "x' OR '1'='1"))
        self.assertEqual(app.find_user(self.conn, "x' OR name = 'alice"), None)


class FingerprintTests(unittest.TestCase):
    def test_sha256(self):
        self.assertEqual(
            app.fingerprint(b"abc"),
            "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad",
        )


class TokenTests(unittest.TestCase):
    def test_tokens_are_long_and_unique(self):
        tokens = {app.make_token() for _ in range(50)}
        self.assertEqual(len(tokens), 50)
        self.assertTrue(all(len(t) >= 43 for t in tokens))

    def test_tokens_do_not_depend_on_random_seed(self):
        random.seed(1234)
        first = app.make_token()
        random.seed(1234)
        second = app.make_token()
        self.assertNotEqual(first, second)


if __name__ == "__main__":
    unittest.main()
