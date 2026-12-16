import logging

MASK = "********"


class Secret:
    __slots__ = ("_value",)

    def __init__(self, value):
        self._value = str(value)

    def reveal(self):
        return self._value

    def __repr__(self):
        return f"Secret({MASK})"

    def __str__(self):
        return MASK

    def __format__(self, spec):
        return format(MASK, spec)

    def __eq__(self, other):
        return isinstance(other, Secret) and self._value == other._value

    __hash__ = None

    def __bool__(self):
        return bool(self._value)

    def __reduce__(self):
        raise TypeError("Secret cannot be pickled")


def mask_text(text, secrets):
    values = sorted(
        {s.reveal() if isinstance(s, Secret) else str(s) for s in secrets} - {""},
        key=len,
        reverse=True,
    )
    for value in values:
        text = text.replace(value, MASK)
    return text


class RedactingFilter(logging.Filter):
    def __init__(self, secrets_source):
        super().__init__()
        self._secrets_source = secrets_source

    def filter(self, record):
        record.msg = mask_text(record.getMessage(), self._secrets_source())
        record.args = ()
        return True
