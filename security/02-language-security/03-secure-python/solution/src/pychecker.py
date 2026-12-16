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
    imports: dict[str, str] = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.asname:
                    imports[alias.asname] = alias.name
                else:
                    root = alias.name.split(".")[0]
                    imports[root] = root
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            for alias in node.names:
                imports[alias.asname or alias.name] = f"{node.module}.{alias.name}"
    return imports


def resolve_call_name(func: ast.expr, imports: dict[str, str]) -> str | None:
    parts: list[str] = []
    node = func
    while isinstance(node, ast.Attribute):
        parts.append(node.attr)
        node = node.value
    if not isinstance(node, ast.Name):
        return None
    root = imports.get(node.id, node.id)
    return ".".join([root, *reversed(parts)])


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
        if name in ("eval", "exec"):
            self.add(node, "PY001")

    def check_shell(self, node, name):
        if name in ("os.system", "os.popen"):
            self.add(node, "PY002")
        elif name.startswith("subprocess.") and name.split(".")[-1] in SUBPROCESS_FUNCTIONS:
            if is_true(keyword_value(node, "shell")):
                self.add(node, "PY002")

    def check_deserialization(self, node, name):
        if name in UNSAFE_LOADS:
            self.add(node, "PY003")
        elif name in ("yaml.load", "yaml.load_all"):
            loader = keyword_value(node, "Loader")
            if loader is None and len(node.args) > 1:
                loader = node.args[1]
            loader_name = resolve_call_name(loader, self.imports) if loader is not None else None
            if loader_name is None or loader_name.split(".")[-1] not in SAFE_YAML_LOADERS:
                self.add(node, "PY003")

    def check_weak_hash(self, node, name):
        if not name.startswith("hashlib."):
            return
        algorithm = name.split(".")[-1]
        if algorithm == "new" and node.args and isinstance(node.args[0], ast.Constant):
            algorithm = str(node.args[0].value).lower()
        if algorithm not in WEAK_HASHES:
            return
        flag = keyword_value(node, "usedforsecurity")
        if not (isinstance(flag, ast.Constant) and flag.value is False):
            self.add(node, "PY005")

    def check_random(self, node, name):
        module, _, function = name.rpartition(".")
        if module == "random" and function in RANDOM_FUNCTIONS:
            if any(word in label for label in self.context for word in SECRET_WORDS):
                self.add(node, "PY006")

    def check_sql(self, node):
        if isinstance(node.func, ast.Attribute) and node.func.attr in ("execute", "executemany", "executescript"):
            if node.args and is_string_building(node.args[0]):
                self.add(node, "PY004")


def suppressed_rules(line: str) -> set[str]:
    match = SUPPRESS_PATTERN.search(line)
    if match is None:
        return set()
    return set(re.findall(r"PY\d{3}", match.group(1)))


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
