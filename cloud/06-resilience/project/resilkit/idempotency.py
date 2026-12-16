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
        # TODO(6): drop an expired entry; then return Outcome("new") and remember the key
        # TODO(6): or Outcome("mismatch") for another fingerprint, Outcome("in_progress"), Outcome("replay", response)
        # TODO(6): hold self._lock for the whole check-and-insert
        return Outcome("new")

    def complete(self, key, response):
        # TODO(6): mark the entry done, store the response, set expires to now + ttl
        pass

    def abandon(self, key):
        # TODO(6): forget the key
        pass


def handle_post(store, key, body, action):
    # TODO(7): no key -> (400, {"error": ...})
    # TODO(7): fingerprint = SHA-256 hex of the body; store.begin(key, fingerprint)
    # TODO(7): mismatch -> 422, in_progress -> 409, replay -> the stored response
    # TODO(7): new -> run action(body); on any error abandon the key and re-raise; else complete the key and return the response
    return action(body)
