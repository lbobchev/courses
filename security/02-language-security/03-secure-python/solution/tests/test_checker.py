import io
import tempfile
import unittest
from pathlib import Path

import pychecker as pc


def rules(source):
    return [finding.rule for finding in pc.check_source(source)]


class ImportResolutionTests(unittest.TestCase):
    def test_plain_import(self):
        self.assertEqual(rules("import subprocess\nsubprocess.run('ls', shell=True)\n"), ["PY002"])

    def test_alias_import(self):
        self.assertEqual(rules("import subprocess as sp\nsp.run('ls', shell=True)\n"), ["PY002"])

    def test_from_import(self):
        self.assertEqual(rules("from subprocess import run\nrun('ls', shell=True)\n"), ["PY002"])

    def test_from_import_alias(self):
        self.assertEqual(rules("from subprocess import run as r\nr('ls', shell=True)\n"), ["PY002"])

    def test_unrelated_name_is_not_resolved(self):
        self.assertEqual(rules("def run(x, shell):\n    return x\nrun('a', shell=True)\n"), [])

    def test_collect_imports_table(self):
        import ast

        table = pc.collect_imports(ast.parse("import os.path\nimport a.b as c\nfrom x import y as z\n"))
        self.assertEqual(table, {"os": "os", "c": "a.b", "z": "x.y"})

    def test_resolve_call_name(self):
        import ast

        call = ast.parse("sp.run(1)").body[0].value
        self.assertEqual(pc.resolve_call_name(call.func, {"sp": "subprocess"}), "subprocess.run")
        call = ast.parse("f()(1)").body[0].value
        self.assertIsNone(pc.resolve_call_name(call.func, {}))


class EvalTests(unittest.TestCase):
    def test_eval_and_exec(self):
        self.assertEqual(rules("eval(x)\nexec(y)\n"), ["PY001", "PY001"])

    def test_literal_eval_is_clean(self):
        self.assertEqual(rules("import ast\nast.literal_eval(x)\n"), [])

    def test_method_named_eval_is_clean(self):
        self.assertEqual(rules("model.eval()\n"), [])


class ShellTests(unittest.TestCase):
    def test_os_system_and_popen(self):
        self.assertEqual(rules("import os\nos.system(c)\nos.popen(c)\n"), ["PY002", "PY002"])

    def test_check_output_shell(self):
        self.assertEqual(rules("import subprocess\nsubprocess.check_output(c, shell=True)\n"), ["PY002"])

    def test_list_arguments_are_clean(self):
        self.assertEqual(rules("import subprocess\nsubprocess.run(['ls', p])\n"), [])
        self.assertEqual(rules("import subprocess\nsubprocess.run(['ls'], shell=False)\n"), [])


class DeserializationTests(unittest.TestCase):
    def test_pickle_and_marshal(self):
        source = "import pickle, marshal\npickle.loads(a)\npickle.load(f)\nmarshal.loads(b)\n"
        self.assertEqual(rules(source), ["PY003", "PY003", "PY003"])

    def test_yaml_without_safe_loader(self):
        source = "import yaml\nyaml.load(a)\nyaml.load(a, Loader=yaml.Loader)\nyaml.unsafe_load(a)\n"
        self.assertEqual(rules(source), ["PY003", "PY003", "PY003"])

    def test_yaml_with_safe_loader_is_clean(self):
        source = "import yaml\nyaml.load(a, Loader=yaml.SafeLoader)\nyaml.load(a, yaml.SafeLoader)\nyaml.safe_load(a)\n"
        self.assertEqual(rules(source), [])

    def test_json_is_clean(self):
        self.assertEqual(rules("import json\njson.loads(a)\n"), [])


class SqlTests(unittest.TestCase):
    def test_fstring_percent_concat_format(self):
        source = (
            "cur.execute(f'SELECT * FROM t WHERE a={a}')\n"
            "cur.execute('SELECT * FROM t WHERE a=%s' % a)\n"
            "cur.execute('SELECT * FROM t WHERE a=' + a)\n"
            "cur.execute('SELECT * FROM t WHERE a={}'.format(a))\n"
        )
        self.assertEqual(rules(source), ["PY004"] * 4)

    def test_parameters_are_clean(self):
        source = "cur.execute('SELECT * FROM t WHERE a=?', (a,))\ncur.execute('SELECT 1')\ncur.execute(f'SELECT 1')\n"
        self.assertEqual(rules(source), [])

    def test_prepared_text_variable_is_clean(self):
        self.assertEqual(rules("cur.execute(QUERY, (a,))\n"), [])


class WeakHashTests(unittest.TestCase):
    def test_md5_and_sha1(self):
        source = "import hashlib\nhashlib.md5(a)\nhashlib.sha1(a)\nhashlib.new('md5')\n"
        self.assertEqual(rules(source), ["PY005"] * 3)

    def test_from_import(self):
        self.assertEqual(rules("from hashlib import md5\nmd5(a)\n"), ["PY005"])

    def test_not_for_security_is_clean(self):
        self.assertEqual(rules("import hashlib\nhashlib.md5(a, usedforsecurity=False)\n"), [])

    def test_sha256_is_clean(self):
        self.assertEqual(rules("import hashlib\nhashlib.sha256(a)\nhashlib.new('sha256')\n"), [])


class RandomTests(unittest.TestCase):
    def test_secret_names_are_flagged(self):
        source = (
            "import random\n"
            "token = random.randint(0, 10**9)\n"
            "def make_session_id():\n"
            "    return random.getrandbits(64)\n"
            "password = ''.join(random.choice('abc') for _ in range(8))\n"
        )
        self.assertEqual(rules(source), ["PY006"] * 3)

    def test_from_import(self):
        self.assertEqual(rules("from random import choice\napi_key = choice(a)\n"), ["PY006"])

    def test_other_uses_are_clean(self):
        source = (
            "import random\n"
            "def shuffle_cards(deck):\n"
            "    random.shuffle(deck)\n"
            "delay = random.uniform(0, 1)\n"
        )
        self.assertEqual(rules(source), [])

    def test_secrets_module_is_clean(self):
        self.assertEqual(rules("import secrets\ntoken = secrets.token_hex(16)\n"), [])

    def test_system_random_is_clean(self):
        self.assertEqual(rules("import random\ntoken = random.SystemRandom().choice(a)\n"), [])


class ReportTests(unittest.TestCase):
    def test_findings_are_sorted_with_positions(self):
        found = pc.check_source("eval(a)\n\nimport os\nos.system(b)\n")
        self.assertEqual([(f.line, f.col, f.rule) for f in found], [(1, 0, "PY001"), (4, 0, "PY002")])

    def test_format_finding(self):
        text = pc.format_finding("a.py", pc.Finding(3, 4, "PY001", "msg"))
        self.assertEqual(text, "a.py:3:5: PY001 msg")

    def test_every_rule_has_a_message(self):
        self.assertEqual(sorted(pc.RULES), [f"PY00{n}" for n in range(1, 7)])


class SuppressionTests(unittest.TestCase):
    def test_matching_comment_suppresses(self):
        self.assertEqual(rules("eval(a)  # secure: ignore PY001\n"), [])

    def test_other_rule_does_not_suppress(self):
        self.assertEqual(rules("eval(a)  # secure: ignore PY002\n"), ["PY001"])

    def test_several_ids(self):
        source = "import os\nos.system(eval(a))  # secure: ignore PY001, PY002\n"
        self.assertEqual(rules(source), [])

    def test_other_line_does_not_suppress(self):
        self.assertEqual(rules("# secure: ignore PY001\neval(a)\n"), ["PY001"])


class CommandLineTests(unittest.TestCase):
    def run_main(self, argv):
        out, err = io.StringIO(), io.StringIO()
        code = pc.main(argv, out, err)
        return code, out.getvalue(), err.getvalue()

    def test_clean_file_exits_zero(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "ok.py"
            path.write_text("x = 1\n")
            self.assertEqual(self.run_main([str(path)]), (0, "", ""))

    def test_findings_exit_one(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "bad.py"
            path.write_text("eval(a)\n")
            code, out, _ = self.run_main([str(path)])
            self.assertEqual(code, 1)
            self.assertIn(f"{path}:1:1: PY001", out)

    def test_directory_is_walked(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "sub").mkdir()
            (Path(tmp) / "sub" / "bad.py").write_text("exec(a)\n")
            (Path(tmp) / "note.txt").write_text("eval(a)\n")
            code, out, _ = self.run_main([tmp])
            self.assertEqual(code, 1)
            self.assertEqual(out.count("PY001"), 1)

    def test_syntax_error_exits_two(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "broken.py"
            path.write_text("def (:\n")
            code, _, err = self.run_main([str(path)])
            self.assertEqual(code, 2)
            self.assertIn("cannot check", err)

    def test_no_arguments_exits_two(self):
        self.assertEqual(self.run_main([])[0], 2)

    def test_missing_file_exits_two(self):
        self.assertEqual(self.run_main(["/nonexistent/file.py"])[0], 2)


if __name__ == "__main__":
    unittest.main()
