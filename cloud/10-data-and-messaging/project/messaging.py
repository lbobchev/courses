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
    # TODO(1): in ONE transaction, insert the order and the outbox row (event_id and the JSON of
    # build_event). Return the event id. A duplicate order id must leave no outbox row.
    return ""


def relay(conn, publish):
    # TODO(2): publish each row with published = 0, in seq order. Mark a row as published after
    # publish(payload) returns. If publish raises, stop and let the error pass. Return the count sent.
    return 0


def handle_event(conn, event):
    # TODO(3): in ONE transaction, insert event["id"] into processed and add
    # event["data"]["amount_cents"] to revenue. Return False for a duplicate id, else True.
    return False


def validate_cloudevent(event):
    # TODO(4): CloudEvents 1.0. id, source, specversion, type: non-empty strings. specversion must be "1.0".
    # Optional: subject and datacontenttype non-empty strings, time in RFC 3339 (RFC3339), dataschema a URI (SCHEME).
    # Return a list of messages; see the tests for the exact text.
    return ["not implemented"]


def deliver_with_dlq(handler, event, max_attempts, dead_letters):
    # TODO(5): call handler(event) up to max_attempts times. Return True on the first success.
    # After the last failure, append {"event", "attempts", "error"} to dead_letters and return False.
    # error is f"{type(error).__name__}: {error}".
    return False
