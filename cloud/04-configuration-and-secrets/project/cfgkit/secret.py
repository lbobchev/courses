import logging

MASK = "********"


class Secret:
    __slots__ = ("_value",)

    def __init__(self, value):
        self._value = str(value)

    def reveal(self):
        return self._value

    def __repr__(self):
        # TODO(1): return "Secret(" + MASK + ")" and never the value
        return self._value

    def __str__(self):
        # TODO(1): return MASK
        return self._value

    def __format__(self, spec):
        # TODO(1): format MASK with the spec, never the value
        return format(self._value, spec)

    def __eq__(self, other):
        return isinstance(other, Secret) and self._value == other._value

    __hash__ = None

    def __bool__(self):
        return bool(self._value)

    def __reduce__(self):
        raise TypeError("Secret cannot be pickled")


def mask_text(text, secrets):
    # TODO(2): replace every secret value in text with MASK, longest value first, skip empty values
    return text


class RedactingFilter(logging.Filter):
    def __init__(self, secrets_source):
        super().__init__()
        self._secrets_source = secrets_source

    def filter(self, record):
        record.msg = mask_text(record.getMessage(), self._secrets_source())
        record.args = ()
        return True
