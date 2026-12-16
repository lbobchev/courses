import json
import re
import sqlite3
import subprocess
import sys
from pathlib import Path
from urllib.parse import urlsplit

TOOLS = Path(__file__).resolve().parent / "tools"
SORT_COLUMNS = {"title": "title", "created": "created_at", "id": "id"}
NAME_RE = re.compile(r"[A-Za-z0-9_][A-Za-z0-9_. -]{0,63}")
ALLOWED_SCHEMES = {"http", "https", "mailto"}
HTML_ESCAPES = str.maketrans(
    {"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#x27;"}
)


class ReportError(Exception):
    pass


def make_db():
    conn = sqlite3.connect(":memory:")
    conn.execute(
        "CREATE TABLE notes (id INTEGER PRIMARY KEY, owner TEXT NOT NULL,"
        " title TEXT NOT NULL, created_at TEXT NOT NULL, secret INTEGER NOT NULL)"
    )
    rows = [
        (1, "alice", "Groceries", "2026-01-03", 0),
        (2, "alice", "Holiday plan 100% done", "2026-01-05", 0),
        (3, "alice", "O'Brien meeting", "2026-01-07", 0),
        (4, "alice", "Private diary", "2026-01-09", 1),
        (5, "bob", "Bob budget", "2026-01-04", 0),
        (6, "bob", "Bob private list", "2026-01-06", 1),
    ]
    conn.executemany("INSERT INTO notes VALUES (?, ?, ?, ?, ?)", rows)
    return conn


def escape_like(term):
    return term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def search_notes(conn, owner, term):
    # TODO(1): use bound parameters. Use escape_like for the LIKE pattern.
    sql = (
        f"SELECT id, title FROM notes WHERE owner = '{owner}' AND secret = 0"
        f" AND title LIKE '%{term}%' ORDER BY id"
    )
    return conn.execute(sql).fetchall()


def sort_notes(conn, owner, column, direction="asc"):
    # TODO(2): map the column through SORT_COLUMNS and allow only asc or desc.
    sql = (
        f"SELECT id FROM notes WHERE owner = '{owner}' AND secret = 0"
        f" ORDER BY {column} {direction}, id"
    )
    return [row[0] for row in conn.execute(sql)]


def count_lines(workdir, filename):
    # TODO(3): check NAME_RE, then run the tool with an argument list and no shell.
    command = f'"{sys.executable}" "{TOOLS / "linecount.py"}" {filename}'
    proc = subprocess.run(
        command, shell=True, cwd=workdir, capture_output=True, text=True, timeout=10
    )
    if proc.returncode != 0:
        raise ReportError(proc.stderr.strip())
    return int(proc.stdout)


def escape_html(text):
    # TODO(4): encode & < > " ' with HTML_ESCAPES.
    return str(text)


def safe_href(url):
    # TODO(5): remove tab and line breaks, then allow only ALLOWED_SCHEMES or a same-site path.
    return url


def json_for_script(value):
    # TODO(6): escape < > & so that the text cannot close a script element.
    return json.dumps(value)


def clean_header_value(value):
    # TODO(7): raise ValueError for CR, LF, NUL, and other control characters except tab.
    return value


def neutralize(text):
    # TODO(8): escape the backslash and every character that is not printable.
    return str(text)


def log_line(user, message):
    return f"user={neutralize(user)} msg={neutralize(message)}"


class Account:
    def __init__(self, name):
        self.name = name
        self.api_key = "TEST-ONLY-NOT-A-KEY"


def greet(template, name):
    # TODO(9): use string.Template and safe_substitute with the name value only.
    return template.format(account=Account(name))


def render_search_page(term, results, back_url):
    items = "".join(f"<li>{escape_html(title)}</li>" for _id, title in results)
    return (
        f"<h1>Results for {escape_html(term)}</h1>"
        f'<form><input name="q" value="{escape_html(term)}"></form>'
        f"<ul>{items}</ul>"
        f'<a href="{escape_html(safe_href(back_url))}">Back</a>'
    )
