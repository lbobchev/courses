import hashlib
import http.client
import io
import json
import pickle
import threading
import unittest

import orderservice as svc
from server import make_server

KEY = b"k" * 32
VALID = {"customer_id": "cust-1", "lines": [{"sku": "WIDGET-1", "qty": 2}], "note": "gift"}


def body(**changes):
    data = dict(VALID)
    data.update(changes)
    return json.dumps(data).encode()


class FakeGateway:
    def __init__(self, result=True, error=None):
        self.result = result
        self.error = error
        self.calls = []

    def charge(self, customer_id, amount_cents):
        self.calls.append((customer_id, amount_cents))
        if self.error:
            raise self.error
        return self.result


def make_service(gateway=None, stock=None):
    sink = io.StringIO()
    inventory = svc.Inventory(stock or {"WIDGET-1": 10, "GADGET-2": 5})
    service = svc.OrderService(inventory, gateway or FakeGateway(), svc.SecurityLogger(sink, clock=lambda: 1_700_000_000))
    return service, sink


def records(sink):
    return [json.loads(line) for line in sink.getvalue().splitlines()]


class DecodeOrderTest(unittest.TestCase):
    def test_valid_order(self):
        order = svc.decode_order(body())
        self.assertEqual(order.customer_id, "cust-1")
        self.assertEqual(order.lines, (("WIDGET-1", 2),))
        self.assertEqual(order.total_cents(), 2500)

    def test_pickle_bytes_are_rejected(self):
        raw = pickle.dumps({"customer_id": "cust-1", "lines": []})
        with self.assertRaises(svc.ValidationError):
            svc.decode_order(raw)

    def test_not_json_and_not_an_object(self):
        for raw in (b"", b"{", b"[1, 2]", b"\xff\xfe", b"NaN", b'"text"'):
            with self.subTest(raw=raw), self.assertRaises(svc.ValidationError):
                svc.decode_order(raw)

    def test_deep_nesting_is_rejected(self):
        with self.assertRaises(svc.ValidationError):
            svc.decode_order(b"[" * 3000 + b"]" * 3000)

    def test_body_size_limit(self):
        with self.assertRaises(svc.ValidationError):
            svc.decode_order(body(note="x" * 5000))

    def test_unknown_field(self):
        with self.assertRaises(svc.ValidationError):
            svc.decode_order(body(is_admin=True))

    def test_customer_id_rules(self):
        for value in ("", "a b", "x" * 41, 5, None, "../x"):
            with self.subTest(value=value), self.assertRaises(svc.ValidationError):
                svc.decode_order(body(customer_id=value))

    def test_quantity_limits(self):
        for qty in (0, -1, 101, 1.5, "2", True, None):
            with self.subTest(qty=qty), self.assertRaises(svc.ValidationError):
                svc.decode_order(body(lines=[{"sku": "WIDGET-1", "qty": qty}]))

    def test_unknown_sku_and_line_shape(self):
        for lines in ([{"sku": "NOPE", "qty": 1}], [{"sku": "WIDGET-1"}], [{"sku": "WIDGET-1", "qty": 1, "price": 1}], ["x"], []):
            with self.subTest(lines=lines), self.assertRaises(svc.ValidationError):
                svc.decode_order(body(lines=lines))

    def test_line_count_limit(self):
        lines = [{"sku": "WIDGET-1", "qty": 1}] * 21
        with self.assertRaises(svc.ValidationError):
            svc.decode_order(body(lines=lines))

    def test_total_limit(self):
        lines = [{"sku": "GIZMO-3", "qty": 100}]
        with self.assertRaises(svc.ValidationError):
            svc.decode_order(body(lines=lines))


class RedactTest(unittest.TestCase):
    def test_sensitive_keys_are_masked(self):
        out = svc.redact({"Password": "p", "api_key": "k", "nested": {"Authorization": "Bearer x"}, "name": "ok"})
        self.assertEqual(out["Password"], "[REDACTED]")
        self.assertEqual(out["api_key"], "[REDACTED]")
        self.assertEqual(out["nested"]["Authorization"], "[REDACTED]")
        self.assertEqual(out["name"], "ok")

    def test_card_numbers_in_text_are_masked(self):
        out = svc.redact({"note": "pay with 4111 1111 1111 1111 please"})
        self.assertEqual(out["note"], "pay with ************1111 please")

    def test_control_characters_and_length(self):
        out = svc.redact({"v": "a\nb\r\x1b[31mc" + "z" * 500})
        self.assertNotIn("\n", out["v"])
        self.assertNotIn("\x1b", out["v"])
        self.assertEqual(len(out["v"]), svc.MAX_FIELD_CHARS)

    def test_lists_are_walked(self):
        self.assertEqual(svc.redact({"items": [{"token": "t"}]})["items"][0]["token"], "[REDACTED]")


class SecurityLoggerTest(unittest.TestCase):
    def test_one_json_line_with_core_fields(self):
        sink = io.StringIO()
        svc.SecurityLogger(sink, clock=lambda: 0).log("login.failure", "failure", actor="alice", request_id="r1", reason="bad password")
        self.assertEqual(sink.getvalue().count("\n"), 1)
        record = json.loads(sink.getvalue())
        self.assertEqual(record["ts"], "1970-01-01T00:00:00+00:00")
        self.assertEqual(record["event"], "login.failure")
        self.assertEqual(record["outcome"], "failure")
        self.assertEqual(record["actor"], "alice")
        self.assertEqual(record["request_id"], "r1")
        self.assertEqual(record["data"], {"reason": "bad password"})

    def test_log_injection_stays_in_one_record(self):
        sink = io.StringIO()
        forged = 'bob\n{"event": "admin.login", "outcome": "success"}'
        svc.SecurityLogger(sink).log("login.failure", "failure", actor=forged)
        lines = sink.getvalue().splitlines()
        self.assertEqual(len(lines), 1)
        self.assertEqual(json.loads(lines[0])["event"], "login.failure")

    def test_fields_cannot_replace_core_fields(self):
        sink = io.StringIO()
        svc.SecurityLogger(sink).log("order.created", "success", ts="forged", data="x")
        record = json.loads(sink.getvalue())
        self.assertEqual(record["event"], "order.created")
        self.assertNotEqual(record["ts"], "forged")
        self.assertEqual(record["data"], {"ts": "forged", "data": "x"})

    def test_secrets_do_not_reach_the_sink(self):
        sink = io.StringIO()
        svc.SecurityLogger(sink).log("login.failure", "failure", password="hunter2", card_number="4111111111111111", detail="ok")
        text = sink.getvalue()
        self.assertNotIn("hunter2", text)
        self.assertNotIn("4111111111111111", text)
        self.assertIn("ok", text)


class PlaceOrderTest(unittest.TestCase):
    def order(self, qty=2):
        return svc.decode_order(body(lines=[{"sku": "WIDGET-1", "qty": qty}]))

    def test_success_charges_and_logs(self):
        service, sink = make_service()
        result = service.place_order(self.order(), "alice", "r1")
        self.assertEqual(result, {"status": "accepted", "order_id": 1, "total_cents": 2500})
        self.assertEqual(service.inventory.stock["WIDGET-1"], 8)
        self.assertEqual(records(sink)[-1]["event"], "order.created")

    def test_gateway_error_fails_closed(self):
        service, sink = make_service(FakeGateway(error=TimeoutError("db password=hunter2")))
        with self.assertRaises(svc.PaymentUnavailable):
            service.place_order(self.order(), "alice", "r1")
        self.assertEqual(service.inventory.stock["WIDGET-1"], 10)
        self.assertEqual(records(sink)[-1]["event"], "payment.error")
        self.assertNotIn("hunter2", sink.getvalue())

    def test_declined_payment_releases_stock(self):
        service, sink = make_service(FakeGateway(result=False))
        result = service.place_order(self.order(), "alice", "r1")
        self.assertEqual(result, {"status": "payment_declined"})
        self.assertEqual(service.inventory.stock["WIDGET-1"], 10)
        self.assertEqual(records(sink)[-1]["event"], "payment.denied")

    def test_only_true_counts_as_approved(self):
        service, _ = make_service(FakeGateway(result="yes"))
        self.assertEqual(service.place_order(self.order(), "a", "r")["status"], "payment_declined")

    def test_partial_reservation_is_rolled_back(self):
        service, sink = make_service(stock={"WIDGET-1": 10, "GADGET-2": 1})
        order = svc.decode_order(body(lines=[{"sku": "WIDGET-1", "qty": 3}, {"sku": "GADGET-2", "qty": 2}]))
        with self.assertRaises(svc.OutOfStock):
            service.place_order(order, "alice", "r1")
        self.assertEqual(service.inventory.stock, {"WIDGET-1": 10, "GADGET-2": 1})
        self.assertEqual(service.gateway.calls, [])
        self.assertEqual(records(sink)[-1]["event"], "order.rejected")


class HandleRequestTest(unittest.TestCase):
    def call(self, service, raw, method="POST", path="/orders"):
        return svc.handle_request(service, method, path, raw, "alice", "r1")

    def test_created(self):
        service, _ = make_service()
        status, payload = self.call(service, body())
        self.assertEqual(status, 201)
        self.assertEqual(payload["status"], "accepted")

    def test_validation_error_is_400_without_internals(self):
        service, sink = make_service()
        status, payload = self.call(service, b"not json")
        self.assertEqual(status, 400)
        self.assertEqual(payload, {"error": "body is not valid JSON"})
        self.assertEqual(records(sink)[-1]["event"], "input.invalid")

    def test_out_of_stock_is_409(self):
        service, _ = make_service(stock={"WIDGET-1": 1})
        self.assertEqual(self.call(service, body())[0], 409)

    def test_declined_is_402(self):
        service, _ = make_service(FakeGateway(result=False))
        self.assertEqual(self.call(service, body())[0], 402)

    def test_gateway_failure_is_503_and_leaks_nothing(self):
        service, _ = make_service(FakeGateway(error=RuntimeError("host=10.0.0.5 password=hunter2")))
        status, payload = self.call(service, body())
        self.assertEqual(status, 503)
        self.assertNotIn("hunter2", json.dumps(payload))

    def test_unexpected_error_is_generic_500_with_an_id(self):
        service, sink = make_service()
        service.inventory = None
        status, payload = self.call(service, body())
        self.assertEqual(status, 500)
        self.assertEqual(set(payload), {"error", "error_id"})
        self.assertEqual(payload["error"], "internal error")
        for word in ("Traceback", "NoneType", "attribute", ".py"):
            self.assertNotIn(word, json.dumps(payload))
        record = records(sink)[-1]
        self.assertEqual(record["event"], "app.error")
        self.assertEqual(record["data"]["error_id"], payload["error_id"])
        self.assertEqual(record["data"]["error_type"], "AttributeError")
        self.assertIn(".py:", record["data"]["where"])

    def test_error_message_text_is_not_logged(self):
        service, sink = make_service(FakeGateway(error=KeyError("secret-in-message")))
        self.call(service, body())
        self.assertNotIn("secret-in-message", sink.getvalue())

    def test_routes(self):
        service, _ = make_service()
        self.assertEqual(self.call(service, b"", path="/nope")[0], 404)
        self.assertEqual(self.call(service, b"", method="GET")[0], 405)


class VerifyUpdateTest(unittest.TestCase):
    BLOB = b"update payload v3"

    def manifest(self, version=3, blob=None):
        return svc.sign_manifest(blob if blob is not None else self.BLOB, version, KEY)

    def test_valid_update(self):
        svc.verify_update(self.BLOB, self.manifest(), KEY, current_version=2)

    def test_changed_file(self):
        with self.assertRaises(svc.IntegrityError):
            svc.verify_update(self.BLOB + b"!", self.manifest(), KEY, 2)

    def test_wrong_key(self):
        with self.assertRaises(svc.IntegrityError):
            svc.verify_update(self.BLOB, self.manifest(), b"x" * 32, 2)

    def test_forged_version(self):
        manifest = self.manifest(version=3)
        manifest["version"] = 9
        with self.assertRaises(svc.IntegrityError):
            svc.verify_update(self.BLOB, manifest, KEY, 2)

    def test_forged_digest_with_matching_file(self):
        evil = b"other payload"
        manifest = self.manifest()
        manifest["sha256"] = hashlib.sha256(evil).hexdigest()
        with self.assertRaises(svc.IntegrityError):
            svc.verify_update(evil, manifest, KEY, 2)

    def test_rollback_is_rejected(self):
        for current in (3, 4):
            with self.subTest(current=current), self.assertRaises(svc.IntegrityError):
                svc.verify_update(self.BLOB, self.manifest(version=3), KEY, current)

    def test_malformed_manifest(self):
        good = self.manifest()
        bad = [
            None,
            [],
            {},
            {**good, "extra": 1},
            {**good, "version": "3"},
            {**good, "version": True},
            {**good, "mac": 5},
            {**good, "mac": "é" * 64},
            {**good, "sha256": "ABC"},
        ]
        for manifest in bad:
            with self.subTest(manifest=manifest), self.assertRaises(svc.IntegrityError):
                svc.verify_update(self.BLOB, manifest, KEY, 2)


class ServerTest(unittest.TestCase):
    def test_post_over_loopback(self):
        service, _ = make_service()
        httpd = make_server(service)
        thread = threading.Thread(target=httpd.serve_forever, daemon=True)
        thread.start()
        try:
            host, port = httpd.server_address
            self.assertEqual(host, "127.0.0.1")
            conn = http.client.HTTPConnection(host, port, timeout=5)
            conn.request("POST", "/orders", body=body())
            response = conn.getresponse()
            self.assertEqual(response.status, 201)
            self.assertEqual(json.loads(response.read())["status"], "accepted")
            conn.request("POST", "/orders", body=b"{")
            response = conn.getresponse()
            self.assertEqual(response.status, 400)
            response.read()
            conn.close()
        finally:
            httpd.shutdown()
            httpd.server_close()
            thread.join(5)


if __name__ == "__main__":
    unittest.main()
