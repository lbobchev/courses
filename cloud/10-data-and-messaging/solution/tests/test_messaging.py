import json
import os
import shutil
import sqlite3
import tempfile
import unittest

import messaging as m


class DbCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.path = os.path.join(self.tmp, "shop.db")
        self.conn = m.connect(self.path)

    def tearDown(self):
        self.conn.close()
        shutil.rmtree(self.tmp)

    def count(self, table, where="1=1"):
        return self.conn.execute(f"SELECT COUNT(*) FROM {table} WHERE {where}").fetchone()[0]

    def total(self):
        return self.conn.execute("SELECT total_cents FROM revenue").fetchone()[0]


class OutboxTest(DbCase):
    def test_order_and_event_are_saved_together(self):
        event_id = m.place_order(self.conn, "o-1", 1250)
        self.assertEqual(self.count("orders"), 1)
        row = self.conn.execute("SELECT payload FROM outbox WHERE event_id = ?", (event_id,)).fetchone()
        event = json.loads(row[0])
        self.assertEqual(event["data"], {"order_id": "o-1", "amount_cents": 1250})
        self.assertEqual(m.validate_cloudevent(event), [])

    def test_failed_order_leaves_no_event(self):
        m.place_order(self.conn, "o-1", 100)
        with self.assertRaises(sqlite3.IntegrityError):
            m.place_order(self.conn, "o-1", 100)
        self.assertEqual(self.count("orders"), 1)
        self.assertEqual(self.count("outbox"), 1)

    def test_relay_publishes_in_order_and_marks_events(self):
        for number in range(3):
            m.place_order(self.conn, f"o-{number}", 10)
        sent = []
        self.assertEqual(m.relay(self.conn, sent.append), 3)
        self.assertEqual([json.loads(p)["subject"] for p in sent], ["o-0", "o-1", "o-2"])
        self.assertEqual(m.relay(self.conn, sent.append), 0)
        self.assertEqual(self.count("outbox", "published = 0"), 0)

    def test_relay_failure_keeps_unsent_events(self):
        for number in range(3):
            m.place_order(self.conn, f"o-{number}", 10)
        sent = []

        def flaky(payload):
            if len(sent) == 1:
                raise ConnectionError("broker down")
            sent.append(payload)

        with self.assertRaises(ConnectionError):
            m.relay(self.conn, flaky)
        self.assertEqual(self.count("outbox", "published = 1"), 1)
        self.assertEqual(m.relay(self.conn, sent.append), 2)
        self.assertEqual(len(sent), 3)

    def test_state_survives_a_new_connection(self):
        m.place_order(self.conn, "o-1", 5)
        other = m.connect(self.path)
        self.assertEqual(other.execute("SELECT COUNT(*) FROM outbox WHERE published = 0").fetchone()[0], 1)
        other.close()


class ConsumerTest(DbCase):
    def event(self, event_id, amount):
        return {"id": event_id, "data": {"amount_cents": amount}}

    def test_event_is_applied_once(self):
        self.assertTrue(m.handle_event(self.conn, self.event("e-1", 300)))
        self.assertFalse(m.handle_event(self.conn, self.event("e-1", 300)))
        self.assertEqual(self.total(), 300)
        self.assertEqual(self.count("processed"), 1)

    def test_different_events_add_up(self):
        m.handle_event(self.conn, self.event("e-1", 300))
        m.handle_event(self.conn, self.event("e-2", 200))
        self.assertEqual(self.total(), 500)

    def test_bad_event_changes_nothing(self):
        with self.assertRaises(KeyError):
            m.handle_event(self.conn, {"id": "e-9", "data": {}})
        self.assertEqual(self.count("processed"), 0)
        self.assertEqual(self.total(), 0)

    def test_at_least_once_delivery_gives_the_right_total(self):
        for number in range(3):
            m.place_order(self.conn, f"o-{number}", 100)
        deliveries = []
        m.relay(self.conn, deliveries.append)
        for payload in deliveries + deliveries:
            m.handle_event(self.conn, json.loads(payload))
        self.assertEqual(self.total(), 300)


class CloudEventTest(unittest.TestCase):
    def valid(self):
        return {"specversion": "1.0", "id": "1", "source": "/a", "type": "com.example.x"}

    def test_minimal_event_is_valid(self):
        self.assertEqual(m.validate_cloudevent(self.valid()), [])

    def test_optional_attributes(self):
        event = self.valid()
        event.update(
            subject="s",
            datacontenttype="application/json",
            time="2026-12-16T10:00:00.5+01:00",
            dataschema="https://example.com/schema/1",
        )
        self.assertEqual(m.validate_cloudevent(event), [])

    def test_each_required_attribute(self):
        for name in ("id", "source", "specversion", "type"):
            event = self.valid()
            del event[name]
            problems = m.validate_cloudevent(event)
            self.assertEqual(len(problems), 1, name)
            self.assertTrue(problems[0].startswith(name), name)

    def test_empty_and_non_string_values(self):
        event = self.valid()
        event["id"] = ""
        event["type"] = 5
        self.assertEqual(len(m.validate_cloudevent(event)), 2)

    def test_specversion_must_be_1_0(self):
        event = self.valid()
        event["specversion"] = "0.3"
        self.assertEqual(m.validate_cloudevent(event), ["specversion must be 1.0"])

    def test_bad_optional_attributes(self):
        event = self.valid()
        event.update(subject="", time="yesterday", dataschema="no-scheme", datacontenttype=3)
        self.assertEqual(len(m.validate_cloudevent(event)), 4)


class DeadLetterTest(unittest.TestCase):
    def test_success_on_first_try(self):
        dead = []
        self.assertTrue(m.deliver_with_dlq(lambda e: None, {"id": "1"}, 3, dead))
        self.assertEqual(dead, [])

    def test_retry_then_success(self):
        calls = []

        def handler(event):
            calls.append(1)
            if len(calls) < 3:
                raise RuntimeError("temporary")

        dead = []
        self.assertTrue(m.deliver_with_dlq(handler, {"id": "1"}, 3, dead))
        self.assertEqual(len(calls), 3)
        self.assertEqual(dead, [])

    def test_poison_message_goes_to_the_dead_letter_list(self):
        calls = []

        def handler(event):
            calls.append(1)
            raise ValueError("bad payload")

        dead = []
        self.assertFalse(m.deliver_with_dlq(handler, {"id": "9"}, 3, dead))
        self.assertEqual(len(calls), 3)
        self.assertEqual(dead, [{"event": {"id": "9"}, "attempts": 3, "error": "ValueError: bad payload"}])


if __name__ == "__main__":
    unittest.main()
