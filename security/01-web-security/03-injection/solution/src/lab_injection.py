import json
import re
import sqlite3
import subprocess
import sys
from pathlib import Path
from string import Template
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
    pattern = "%" + escape_like(term) + "%"
    cursor = conn.execute(
        "SELECT id, title FROM notes WHERE owner = ? AND secret = 0"
        " AND title LIKE ? ESCAPE '\\' ORDER BY id",
        (owner, pattern),
    )
    return cursor.fetchall()


def sort_notes(conn, owner, column, direction="asc"):
    if column not in SORT_COLUMNS:
        raise ValueError("unknown sort column")
    if direction.lower() not in ("asc", "desc"):
        raise ValueError("unknown sort direction")
    sql = (
        "SELECT id FROM notes WHERE owner = ? AND secret = 0"
        f" ORDER BY {SORT_COLUMNS[column]} {direction.upper()}, id"
    )
    return [row[0] for row in conn.execute(sql, (owner,))]


def count_lines(workdir, filename):
    if not NAME_RE.fullmatch(filename):
        raise ValueError("bad file name")
    argv = [sys.executable, str(TOOLS / "linecount.py"), "--", filename]
    proc = subprocess.run(argv, cwd=workdir, capture_output=True, text=True, timeout=10)
    if proc.returncode != 0:
        raise ReportError(proc.stderr.strip())
    return int(proc.stdout)


def escape_html(text):
    return str(text).translate(HTML_ESCAPES)


def safe_href(url):
    cleaned = "".join(ch for ch in url if ch not in "\t\r\n").strip()
    if cleaned[:2] in ("//", "/\\", "\\\\", "\\/"):
        return "#"
    scheme = urlsplit(cleaned).scheme.lower()
    if scheme in ALLOWED_SCHEMES or scheme == "":
        return cleaned
    return "#"


def json_for_script(value):
    text = json.dumps(value)
    return text.replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")


def clean_header_value(value):
    for ch in value:
        if ch in "\r\n\x00" or (ord(ch) < 0x20 and ch != "\t") or ord(ch) == 0x7F:
            raise ValueError("control character in header value")
    return value


def neutralize(text):
    text = str(text).replace("\\", "\\\\")
    return "".join(
        ch if ch.isprintable() else ch.encode("unicode_escape").decode("ascii")
        for ch in text
    )


def log_line(user, message):
    return f"user={neutralize(user)} msg={neutralize(message)}"


class Account:
    def __init__(self, name):
        self.name = name
        self.api_key = "TEST-ONLY-NOT-A-KEY"


def greet(template, name):
    return Template(template).safe_substitute(name=name)


def render_search_page(term, results, back_url):
    items = "".join(f"<li>{escape_html(title)}</li>" for _id, title in results)
    return (
        f"<h1>Results for {escape_html(term)}</h1>"
        f'<form><input name="q" value="{escape_html(term)}"></form>'
        f"<ul>{items}</ul>"
        f'<a href="{escape_html(safe_href(back_url))}">Back</a>'
    )
