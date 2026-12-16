import json
import re
import sqlite3
import uuid
from datetime import datetime, timezone

SCHEMA = """
CREATE TABLE IF NOT EXISTS orders (
    id TEXT PRIMARY KEY,
    amount_cents INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS outbox (
    seq INTEGER PRIMARY KEY AUTOINCREMENT,
    event_id TEXT NOT NULL UNIQUE,
    payload TEXT NOT NULL,
    published INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS processed (
    event_id TEXT PRIMARY KEY
);
CREATE TABLE IF NOT EXISTS revenue (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    total_cents INTEGER NOT NULL
);
INSERT OR IGNORE INTO revenue (id, total_cents) VALUES (1, 0);
"""

RFC3339 = re.compile(r"^\d{4}-\d{2}-\d{2}[Tt]\d{2}:\d{2}:\d{2}(\.\d+)?([Zz]|[+-]\d{2}:\d{2})$")
SCHEME = re.compile(r"^[A-Za-z][A-Za-z0-9+.-]*:")


def connect(path):
    conn = sqlite3.connect(path)
    conn.executescript(SCHEMA)
    return conn


def build_event(order_id, amount_cents):
    return {
        "specversion": "1.0",
        "id": str(uuid.uuid4()),
        "source": "/shop/orders",
        "type": "com.example.order.placed",
        "subject": order_id,
        "time": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "datacontenttype": "application/json",
        "data": {"order_id": order_id, "amount_cents": amount_cents},
    }


def place_order(conn, order_id, amount_cents):
    event = build_event(order_id, amount_cents)
    with conn:
        conn.execute("INSERT INTO orders (id, amount_cents) VALUES (?, ?)", (order_id, amount_cents))
        conn.execute(
            "INSERT INTO outbox (event_id, payload) VALUES (?, ?)",
            (event["id"], json.dumps(event)),
        )
    return event["id"]


def relay(conn, publish):
    sent = 0
    rows = conn.execute("SELECT seq, payload FROM outbox WHERE published = 0 ORDER BY seq").fetchall()
    for seq, payload in rows:
        publish(payload)
        with conn:
            conn.execute("UPDATE outbox SET published = 1 WHERE seq = ?", (seq,))
        sent += 1
    return sent


def handle_event(conn, event):
    try:
        with conn:
            conn.execute("INSERT INTO processed (event_id) VALUES (?)", (event["id"],))
            conn.execute(
                "UPDATE revenue SET total_cents = total_cents + ? WHERE id = 1",
                (event["data"]["amount_cents"],),
            )
    except sqlite3.IntegrityError:
        return False
    return True


def validate_cloudevent(event):
    problems = []
    for name in ("id", "source", "specversion", "type"):
        value = event.get(name)
        if not isinstance(value, str) or not value:
            problems.append(f"{name} is required and must be a non-empty string")
    if event.get("specversion") not in (None, "1.0") and isinstance(event.get("specversion"), str):
        problems.append("specversion must be 1.0")
    for name in ("subject", "datacontenttype"):
        if name in event and (not isinstance(event[name], str) or not event[name]):
            problems.append(f"{name} must be a non-empty string")
    if "time" in event and not (isinstance(event["time"], str) and RFC3339.match(event["time"])):
        problems.append("time must be an RFC 3339 timestamp")
    if "dataschema" in event:
        value = event["dataschema"]
        if not (isinstance(value, str) and SCHEME.match(value)):
            problems.append("dataschema must be a URI")
    return problems


def deliver_with_dlq(handler, event, max_attempts, dead_letters):
    for attempt in range(1, max_attempts + 1):
        try:
            handler(event)
            return True
        except Exception as error:
            last = f"{type(error).__name__}: {error}"
    dead_letters.append({"event": event, "attempts": max_attempts, "error": last})
    return False
