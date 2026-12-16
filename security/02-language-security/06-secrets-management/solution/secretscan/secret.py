import hmac
import os

MASK = "****"


class Secret:
    __slots__ = ("_value",)

    def __init__(self, value):
        self._value = value

    def reveal(self):
        return self._value

    def __repr__(self):
        return f"Secret('{MASK}')"

    def __str__(self):
        return MASK

    def __bool__(self):
        return bool(self._value)

    def __eq__(self, other):
        if not isinstance(other, Secret):
            return NotImplemented
        return hmac.compare_digest(self._value.encode(), other._value.encode())

    __hash__ = None

    def __reduce__(self):
        raise TypeError("Secret cannot be pickled")


def load_secret(name, environ=None):
    env = os.environ if environ is None else environ
    file_key = f"{name}_FILE"
    if file_key in env:
        with open(env[file_key], encoding="utf-8") as handle:
            value = handle.read().removesuffix("\n")
    elif name in env:
        value = env[name]
    else:
        raise LookupError(f"secret {name} is not set")
    if not value:
        raise ValueError(f"secret {name} is empty")
    return Secret(value)
