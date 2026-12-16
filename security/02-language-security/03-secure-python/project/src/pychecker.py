import ast
import re
import sys
from dataclasses import dataclass
from pathlib import Path

RULES = {
    "PY001": "eval or exec runs text as code (CWE-95; Bandit B307 B102; Ruff S307 S102)",
    "PY002": "shell command built for a shell (CWE-78; Bandit B602 B605; Ruff S602 S605)",
    "PY003": "unsafe deserialization of data (CWE-502; Bandit B301 B506; Ruff S301 S506)",
    "PY004": "SQL text built with string operations (CWE-89; Bandit B608; Ruff S608)",
    "PY005": "weak hash used for security (CWE-328; Bandit B324; Ruff S324)",
    "PY006": "random module used to make a secret (CWE-338; Bandit B311; Ruff S311)",
}

SECRET_WORDS = ("token", "secret", "password", "passwd", "key", "session", "nonce", "salt", "otp", "csrf")
RANDOM_FUNCTIONS = frozenset(
    {"random", "randint", "randrange", "choice", "choices", "getrandbits", "randbytes", "sample", "uniform"}
)
UNSAFE_LOADS = frozenset(
    {
        "pickle.load",
        "pickle.loads",
        "pickle.Unpickler",
        "marshal.load",
        "marshal.loads",
        "yaml.unsafe_load",
        "yaml.unsafe_load_all",
    }
)
SAFE_YAML_LOADERS = frozenset({"SafeLoader", "CSafeLoader", "BaseLoader"})
SUBPROCESS_FUNCTIONS = frozenset(
    {"run", "call", "check_call", "check_output", "Popen", "getoutput", "getstatusoutput"}
)
WEAK_HASHES = frozenset({"md5", "sha1"})
SUPPRESS_PATTERN = re.compile(r"#\s*secure:\s*ignore\s+(PY\d{3}(?:[\s,]+PY\d{3})*)")


@dataclass(frozen=True, order=True)
class Finding:
    line: int
    col: int
    rule: str
    message: str


def collect_imports(tree: ast.AST) -> dict[str, str]:
    # TODO(1): map each local name to its full name.
    # "import os.path" -> os, "import a.b as c" -> c=a.b, "from x import y as z" -> z=x.y
    return {}


def resolve_call_name(func: ast.expr, imports: dict[str, str]) -> str | None:
    # TODO(1): turn the callee into a dotted name, for example sp.run -> subprocess.run. Return None for other shapes.
    return None


def keyword_value(call: ast.Call, name: str) -> ast.expr | None:
    for keyword in call.keywords:
        if keyword.arg == name:
            return keyword.value
    return None


def is_true(node: ast.expr | None) -> bool:
    return isinstance(node, ast.Constant) and node.value is True


def is_string_building(node: ast.expr) -> bool:
    if isinstance(node, ast.JoinedStr):
        return any(isinstance(part, ast.FormattedValue) for part in node.values)
    if isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Mod, ast.Add)):
        return any(
            isinstance(side, ast.Constant) and isinstance(side.value, str) for side in (node.left, node.right)
        ) or is_string_building(node.left)
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "format":
        return isinstance(node.func.value, ast.Constant) and isinstance(node.func.value.value, str)
    return False


def target_names(node: ast.AST) -> list[str]:
    if isinstance(node, ast.Name):
        return [node.id]
    if isinstance(node, ast.Attribute):
        return [node.attr]
    if isinstance(node, (ast.Tuple, ast.List)):
        return [name for item in node.elts for name in target_names(item)]
    return []


class Visitor(ast.NodeVisitor):
    def __init__(self, imports: dict[str, str]):
        self.imports = imports
        self.findings: list[Finding] = []
        self.context: list[str] = []

    def add(self, node: ast.AST, rule: str) -> None:
        self.findings.append(Finding(node.lineno, node.col_offset, rule, RULES[rule]))

    def visit_FunctionDef(self, node):
        self.context.append(node.name.lower())
        self.generic_visit(node)
        self.context.pop()

    visit_AsyncFunctionDef = visit_FunctionDef

    def visit_Assign(self, node):
        names = [name.lower() for target in node.targets for name in target_names(target)]
        self.context.extend(names)
        self.generic_visit(node)
        del self.context[len(self.context) - len(names) :]

    def visit_AnnAssign(self, node):
        names = [name.lower() for name in target_names(node.target)]
        self.context.extend(names)
        self.generic_visit(node)
        del self.context[len(self.context) - len(names) :]

    def visit_Call(self, node):
        name = resolve_call_name(node.func, self.imports)
        if name is not None:
            self.check_eval(node, name)
            self.check_shell(node, name)
            self.check_deserialization(node, name)
            self.check_weak_hash(node, name)
            self.check_random(node, name)
        self.check_sql(node)
        self.generic_visit(node)

    def check_eval(self, node, name):
        # TODO(2): report PY001 for eval and exec calls.
        return

    def check_shell(self, node, name):
        # TODO(2): report PY002 for os.system, os.popen, and subprocess calls with shell=True.
        return

    def check_deserialization(self, node, name):
        # TODO(3): report PY003 for pickle, marshal, yaml.unsafe_load, and yaml.load without a safe loader.
        return

    def check_weak_hash(self, node, name):
        # TODO(4): report PY005 for hashlib md5 and sha1 unless usedforsecurity=False is a constant.
        return

    def check_random(self, node, name):
        # TODO(4): report PY006 for random functions inside an assignment or function whose name has a secret word.
        return

    def check_sql(self, node):
        # TODO(3): report PY004 when the first argument of execute, executemany, or executescript is built from a string.
        return

def suppressed_rules(line: str) -> set[str]:
    # TODO(5): read the rule ids from a "# secure: ignore PY001" comment (SUPPRESS_PATTERN).
    return set()


def check_source(source: str, filename: str = "<string>") -> list[Finding]:
    tree = ast.parse(source, filename=filename)
    visitor = Visitor(collect_imports(tree))
    visitor.visit(tree)
    lines = source.splitlines()
    kept = []
    for finding in sorted(set(visitor.findings)):
        line = lines[finding.line - 1] if finding.line <= len(lines) else ""
        if finding.rule not in suppressed_rules(line):
            kept.append(finding)
    return kept


def check_file(path) -> list[Finding]:
    path = Path(path)
    return check_source(path.read_text(encoding="utf-8"), str(path))


def format_finding(path, finding: Finding) -> str:
    return f"{path}:{finding.line}:{finding.col + 1}: {finding.rule} {finding.message}"


def iter_python_files(paths):
    for raw in paths:
        path = Path(raw)
        if path.is_dir():
            yield from sorted(path.rglob("*.py"))
        else:
            yield path


def main(argv=None, out=None, err=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    out = out or sys.stdout
    err = err or sys.stderr
    if not argv:
        print("usage: pychecker PATH [PATH ...]", file=err)
        return 2
    status = 0
    for path in iter_python_files(argv):
        try:
            findings = check_file(path)
        except (OSError, SyntaxError, UnicodeDecodeError) as error:
            print(f"{path}: cannot check: {error}", file=err)
            status = 2
            continue
        for finding in findings:
            print(format_finding(path, finding), file=out)
        if findings and status == 0:
            status = 1
    return status


if __name__ == "__main__":
    sys.exit(main())
