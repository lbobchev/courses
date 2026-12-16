import hashlib
import hmac
import json
import re
import secrets
import time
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
    if not isinstance(raw, (bytes, bytearray)) or len(raw) > MAX_BODY_BYTES:
        raise ValidationError("body is missing or too large")
    try:
        data = json.loads(bytes(raw).decode("utf-8"), parse_constant=reject_constant)
    except (UnicodeDecodeError, ValueError, RecursionError):
        raise ValidationError("body is not valid JSON") from None
    if not isinstance(data, dict):
        raise ValidationError("body must be a JSON object")
    unknown = set(data) - {"customer_id", "lines", "note"}
    if unknown:
        raise ValidationError("unknown field in body")
    customer_id = data.get("customer_id")
    if not isinstance(customer_id, str) or not CUSTOMER_ID.fullmatch(customer_id):
        raise ValidationError("customer_id is not valid")
    note = data.get("note", "")
    if not isinstance(note, str) or len(note) > MAX_FIELD_CHARS:
        raise ValidationError("note is not valid")
    raw_lines = data.get("lines")
    if not isinstance(raw_lines, list) or not 1 <= len(raw_lines) <= MAX_LINES:
        raise ValidationError(f"lines must hold 1 to {MAX_LINES} items")
    lines = []
    for item in raw_lines:
        if not isinstance(item, dict) or set(item) != {"sku", "qty"}:
            raise ValidationError("each line needs sku and qty")
        sku, qty = item["sku"], item["qty"]
        if not isinstance(sku, str) or sku not in CATALOG:
            raise ValidationError("unknown sku")
        if isinstance(qty, bool) or not isinstance(qty, int) or not 1 <= qty <= MAX_QTY:
            raise ValidationError(f"qty must be a whole number from 1 to {MAX_QTY}")
        lines.append((sku, qty))
    order = Order(customer_id, tuple(lines), note)
    if order.total_cents() > MAX_TOTAL_CENTS:
        raise ValidationError("order total is above the limit")
    return order


def redact(value, key=None):
    if key is not None and any(part in key.lower() for part in SENSITIVE_KEY_PARTS):
        return "[REDACTED]"
    if isinstance(value, dict):
        return {str(k): redact(v, str(k)) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [redact(v) for v in value]
    if isinstance(value, str):
        text = CARD_NUMBER.sub(mask_card, value)
        text = CONTROL_CHARS.sub("?", text)
        return text[:MAX_FIELD_CHARS]
    return value


def mask_card(match):
    digits = re.sub(r"\D", "", match.group())
    return "*" * (len(digits) - 4) + digits[-4:]


class SecurityLogger:
    def __init__(self, sink, clock=time.time):
        self.sink = sink
        self.clock = clock

    def log(self, event, outcome, actor="-", request_id="-", **fields):
        stamp = datetime.fromtimestamp(self.clock(), tz=timezone.utc).isoformat()
        record = {
            "ts": stamp,
            "event": event,
            "outcome": outcome,
            "actor": redact(actor),
            "request_id": redact(request_id),
            "data": redact(fields),
        }
        self.sink.write(json.dumps(record, sort_keys=True) + "\n")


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
        reserved = []
        try:
            for sku, qty in order.lines:
                self.inventory.reserve(sku, qty)
                reserved.append((sku, qty))
        except OutOfStock:
            self.release_all(reserved)
            self.logger.log("order.rejected", "failure", actor, request_id, reason="out_of_stock")
            raise
        try:
            approved = self.gateway.charge(order.customer_id, order.total_cents())
        except Exception as error:
            self.release_all(reserved)
            self.logger.log("payment.error", "failure", actor, request_id, error_type=type(error).__name__)
            raise PaymentUnavailable() from error
        if approved is not True:
            self.release_all(reserved)
            self.logger.log("payment.denied", "failure", actor, request_id, customer_id=order.customer_id)
            return {"status": "payment_declined"}
        order_id = self.next_id
        self.next_id += 1
        self.logger.log("order.created", "success", actor, request_id, order_id=order_id, total_cents=order.total_cents())
        return {"status": "accepted", "order_id": order_id, "total_cents": order.total_cents()}

    def release_all(self, reserved):
        for sku, qty in reserved:
            self.inventory.release(sku, qty)


def handle_request(service, method, path, raw_body, actor, request_id):
    if path != "/orders":
        return 404, {"error": "not found"}
    if method != "POST":
        return 405, {"error": "method not allowed"}
    try:
        order = decode_order(raw_body)
        result = service.place_order(order, actor, request_id)
    except ValidationError as error:
        service.logger.log("input.invalid", "failure", actor, request_id, body_bytes=len(raw_body or b""))
        return 400, {"error": error.public_message}
    except OutOfStock:
        return 409, {"error": "item out of stock"}
    except PaymentUnavailable:
        return 503, {"error": "payment service unavailable"}
    except Exception as error:
        error_id = secrets.token_hex(6)
        service.logger.log(
            "app.error",
            "failure",
            actor,
            request_id,
            error_id=error_id,
            error_type=type(error).__name__,
            where=error_location(error),
        )
        return 500, {"error": "internal error", "error_id": error_id}
    if result["status"] == "payment_declined":
        return 402, {"error": "payment declined"}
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
    if not isinstance(manifest, dict) or set(manifest) != {"version", "sha256", "mac"}:
        raise IntegrityError("manifest is malformed")
    version, digest, mac = manifest["version"], manifest["sha256"], manifest["mac"]
    if isinstance(version, bool) or not isinstance(version, int):
        raise IntegrityError("manifest is malformed")
    if not isinstance(digest, str) or not HEX_SHA256.fullmatch(digest) or not isinstance(mac, str):
        raise IntegrityError("manifest is malformed")
    expected = manifest_mac(key, version, digest)
    if not hmac.compare_digest(expected.encode(), mac.encode("utf-8", "replace")):
        raise IntegrityError("manifest signature is not valid")
    actual = hashlib.sha256(blob).hexdigest()
    if not hmac.compare_digest(actual.encode(), digest.encode()):
        raise IntegrityError("file does not match the manifest")
    if version <= current_version:
        raise IntegrityError("version is not newer than the installed version")
