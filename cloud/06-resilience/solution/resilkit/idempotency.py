import hashlib
import threading
from dataclasses import dataclass


@dataclass(frozen=True)
class Outcome:
    kind: str
    response: object = None


class _Entry:
    def __init__(self, fingerprint):
        self.fingerprint = fingerprint
        self.done = False
        self.response = None
        self.expires = None


class IdempotencyStore:
    def __init__(self, clock, ttl=86400.0):
        self._clock = clock
        self._ttl = ttl
        self._lock = threading.Lock()
        self._entries = {}

    def begin(self, key, fingerprint):
        with self._lock:
            entry = self._entries.get(key)
            if entry is not None and entry.expires is not None and entry.expires <= self._clock.now():
                del self._entries[key]
                entry = None
            if entry is None:
                self._entries[key] = _Entry(fingerprint)
                return Outcome("new")
            if entry.fingerprint != fingerprint:
                return Outcome("mismatch")
            if not entry.done:
                return Outcome("in_progress")
            return Outcome("replay", entry.response)

    def complete(self, key, response):
        with self._lock:
            entry = self._entries[key]
            entry.done = True
            entry.response = response
            entry.expires = self._clock.now() + self._ttl

    def abandon(self, key):
        with self._lock:
            self._entries.pop(key, None)


def handle_post(store, key, body, action):
    if not key:
        return 400, {"error": "Idempotency-Key header is required"}
    fingerprint = hashlib.sha256(body.encode("utf-8")).hexdigest()
    outcome = store.begin(key, fingerprint)
    if outcome.kind == "mismatch":
        return 422, {"error": "key was used with a different request"}
    if outcome.kind == "in_progress":
        return 409, {"error": "a request with this key is still running"}
    if outcome.kind == "replay":
        return outcome.response
    try:
        response = action(body)
    except BaseException:
        store.abandon(key)
        raise
    store.complete(key, response)
    return response
