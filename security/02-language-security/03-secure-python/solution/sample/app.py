import ast
import hashlib
import json
import operator
import secrets
import sqlite3
import subprocess

_OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
}


def calc(expression: str) -> float:
    if len(expression) > 100:
        raise ValueError("expression is too long")

    def walk(node):
        if isinstance(node, ast.Expression):
            return walk(node.body)
        if isinstance(node, ast.Constant) and type(node.value) in (int, float):
            return node.value
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
            return -walk(node.operand)
        if isinstance(node, ast.BinOp) and type(node.op) in _OPERATORS:
            return _OPERATORS[type(node.op)](walk(node.left), walk(node.right))
        raise ValueError("expression not allowed")

    try:
        return walk(ast.parse(expression.strip(), mode="eval"))
    except (SyntaxError, ZeroDivisionError, RecursionError) as error:
        raise ValueError("bad expression") from error


def run_report(path: str) -> int:
    result = subprocess.run(["wc", "-l", "--", path], capture_output=True, text=True, check=True)
    return int(result.stdout.split()[0])


def load_settings(text: str) -> dict:
    settings = json.loads(text)
    if not isinstance(settings, dict):
        raise ValueError("settings must be an object")
    return settings


def find_user(conn: sqlite3.Connection, name: str):
    row = conn.execute("SELECT id, name FROM users WHERE name = ?", (name,)).fetchone()
    return row


def fingerprint(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def make_token() -> str:
    return secrets.token_urlsafe(32)
