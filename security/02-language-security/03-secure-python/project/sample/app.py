import hashlib
import pickle
import random
import sqlite3
import subprocess


def calc(expression: str) -> float:
    # TODO(6a): replace eval with a small evaluator built on ast. Allow numbers, + - * / // % and unary minus.
    return eval(expression)


def run_report(path: str) -> int:
    # TODO(6b): pass an argument list to subprocess and do not use a shell.
    result = subprocess.run(f"wc -l {path}", shell=True, capture_output=True, text=True, check=True)
    return int(result.stdout.split()[0])


def load_settings(text: str) -> dict:
    # TODO(6c): settings are JSON text now. Return the object and reject other shapes with ValueError.
    return pickle.loads(bytes.fromhex(text))


def find_user(conn: sqlite3.Connection, name: str):
    # TODO(6d): use a query parameter.
    row = conn.execute(f"SELECT id, name FROM users WHERE name = '{name}'").fetchone()
    return row


def fingerprint(data: bytes) -> str:
    # TODO(6e): use SHA-256.
    return hashlib.md5(data).hexdigest()


def make_token() -> str:
    # TODO(6f): use the secrets module and 32 random bytes.
    token = "".join(random.choice("abcdef0123456789") for _ in range(32))
    return token
