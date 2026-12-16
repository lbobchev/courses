from dataclasses import dataclass

from .secret import Secret

MISSING = object()
TRUE_WORDS = {"1", "true", "yes", "on"}
FALSE_WORDS = {"0", "false", "no", "off"}
TYPES = {"str", "int", "float", "bool", "secret", "list"}


class ConfigError(Exception):
    def __init__(self, errors):
        self.errors = list(errors)
        super().__init__("; ".join(self.errors))


@dataclass(frozen=True)
class Field:
    type: str = "str"
    default: object = MISSING
    minimum: float | None = None
    maximum: float | None = None
    choices: tuple | None = None

    def __post_init__(self):
        if self.type not in TYPES:
            raise ValueError(f"unknown field type: {self.type}")


def coerce(field, raw):
    # TODO(3): convert raw to field.type (text to int, float, bool, list; wrap secrets)
    # TODO(3): raise ValueError with a clear message for a bad value, a value out of range, or a value not in choices
    return raw


class Schema:
    def __init__(self, fields):
        self.fields = dict(fields)

    def validate(self, values):
        # TODO(4): coerce each field, apply defaults, and raise one ConfigError that lists every problem
        # TODO(4): error texts: "<key>: required", "<key>: unknown key", "<key>: <reason>"
        return dict(values)
