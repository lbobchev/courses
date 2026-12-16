import hmac
import os

MASK = "****"


class Secret:
    __slots__ = ("_value",)

    def __init__(self, value):
        self._value = value

    def reveal(self):
        return self._value

    # TODO(8): return MASK in __str__ and Secret('****') in __repr__.
    def __repr__(self):
        return f"Secret({self._value!r})"

    def __str__(self):
        return self._value

    def __bool__(self):
        return bool(self._value)

    def __eq__(self, other):
        if not isinstance(other, Secret):
            return NotImplemented
        return hmac.compare_digest(self._value.encode(), other._value.encode())

    __hash__ = None

    def __reduce__(self):
        raise TypeError("Secret cannot be pickled")


# TODO(8): read NAME_FILE (a path) first, then NAME. Remove one trailing newline from a file value.
# Raise LookupError when both are missing and ValueError when the value is empty. Return a Secret.
def load_secret(name, environ=None):
    raise NotImplementedError("TODO(8)")
