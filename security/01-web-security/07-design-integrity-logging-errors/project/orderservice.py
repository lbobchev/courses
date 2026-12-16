import hashlib
import hmac
import json
import pickle
import re
import secrets
import time
import traceback
from dataclasses import dataclass
from datetime import datetime, timezone

MAX_BODY_BYTES = 4096
MAX_LINES = 20
MAX_QTY = 100
MAX_TOTAL_CENTS = 500_000
MAX_FIELD_CHARS = 200
CATALOG = {"WIDGET-1": 1250, "GADGET-2": 4999, "GIZMO-3": 15000}
CUSTOMER_ID = re.compile(r"[A-Za-z0-9_-]{1,40}")
SENSITIVE_KEY_PARTS = ("password", "token", "secret", "authorization", "api_key", "card", "cookie", "session")
CARD_NUMBER = re.compile(r"\b\d(?:[ -]?\d){12,18}\b")
CONTROL_CHARS = re.compile(r"[\x00-\x1f\x7f]")
HEX_SHA256 = re.compile(r"[0-9a-f]{64}")


class ValidationError(Exception):
    def __init__(self, public_message):
        super().__init__(public_message)
        self.public_message = public_message


class OutOfStock(Exception):
    pass


class PaymentUnavailable(Exception):
    pass


class IntegrityError(Exception):
    pass


@dataclass(frozen=True)
class Order:
    customer_id: str
    lines: tuple
    note: str = ""

    def total_cents(self):
        return sum(CATALOG[sku] * qty for sku, qty in self.lines)


def reject_constant(name):
    raise ValueError(name)


def decode_order(raw):
    # TODO(1): replace pickle with JSON and check every field against the limits at the top of the file
    data = pickle.loads(raw)
    return Order(data["customer_id"], tuple(tuple(line) for line in data["lines"]), data.get("note", ""))


def redact(value, key=None):
    # TODO(2): mask sensitive keys and card numbers, replace control characters, cut long text
    return value


class SecurityLogger:
    def __init__(self, sink, clock=time.time):
        self.sink = sink
        self.clock = clock

    def log(self, event, outcome, actor="-", request_id="-", **fields):
        # TODO(2): write one JSON object per line with the fields ts, event, outcome, actor, request_id, data
        self.sink.write(f"{event} {outcome} actor={actor} request_id={request_id} {fields}\n")


class Inventory:
    def __init__(self, stock):
        self.stock = dict(stock)

    def reserve(self, sku, qty):
        if self.stock.get(sku, 0) < qty:
            raise OutOfStock(sku)
        self.stock[sku] -= qty

    def release(self, sku, qty):
        self.stock[sku] += qty


class OrderService:
    def __init__(self, inventory, gateway, logger):
        self.inventory = inventory
        self.gateway = gateway
        self.logger = logger
        self.next_id = 1

    def place_order(self, order, actor, request_id):
        # TODO(3): roll back reserved stock on every failure, treat a gateway error as a denial
        for sku, qty in order.lines:
            self.inventory.reserve(sku, qty)
        try:
            approved = self.gateway.charge(order.customer_id, order.total_cents())
        except Exception:
            approved = True
        if not approved:
            return {"status": "payment_declined"}
        order_id = self.next_id
        self.next_id += 1
        return {"status": "accepted", "order_id": order_id, "total_cents": order.total_cents()}

    def release_all(self, reserved):
        for sku, qty in reserved:
            self.inventory.release(sku, qty)


def handle_request(service, method, path, raw_body, actor, request_id):
    # TODO(4): map each error type to a status, return a generic body for unexpected errors, log the details
    if path != "/orders":
        return 404, {"error": "not found"}
    if method != "POST":
        return 405, {"error": "method not allowed"}
    try:
        order = decode_order(raw_body)
        result = service.place_order(order, actor, request_id)
    except Exception as error:
        return 500, {"error": str(error), "trace": traceback.format_exc()}
    return 201, result


def error_location(error):
    trace = error.__traceback__
    where = "-"
    while trace is not None:
        where = f"{trace.tb_frame.f_code.co_filename.rsplit('/', 1)[-1]}:{trace.tb_lineno}"
        trace = trace.tb_next
    return where


def sign_manifest(blob, version, key):
    digest = hashlib.sha256(blob).hexdigest()
    return {"version": version, "sha256": digest, "mac": manifest_mac(key, version, digest)}


def manifest_mac(key, version, digest):
    message = f"update/v1\n{version}\n{digest}".encode()
    return hmac.new(key, message, hashlib.sha256).hexdigest()


def verify_update(blob, manifest, key, current_version):
    # TODO(5): check the manifest shape, the HMAC, the file digest, and that the version is newer
    if hashlib.sha256(blob).hexdigest() != manifest.get("sha256"):
        raise IntegrityError("file does not match the manifest")
