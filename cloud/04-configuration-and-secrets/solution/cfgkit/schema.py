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
    kind = field.type
    if kind == "secret":
        return raw if isinstance(raw, Secret) else Secret(raw)
    if kind == "str":
        if not isinstance(raw, str):
            raise ValueError(f"expected a string, got {type(raw).__name__}")
        value = raw
    elif kind == "int":
        if isinstance(raw, bool):
            raise ValueError("expected an integer, got a boolean")
        if isinstance(raw, int):
            value = raw
        elif isinstance(raw, str):
            try:
                value = int(raw.strip())
            except ValueError:
                raise ValueError(f"expected an integer, got {raw!r}") from None
        else:
            raise ValueError(f"expected an integer, got {type(raw).__name__}")
    elif kind == "float":
        if isinstance(raw, bool):
            raise ValueError("expected a number, got a boolean")
        try:
            value = float(raw)
        except (TypeError, ValueError):
            raise ValueError(f"expected a number, got {raw!r}") from None
    elif kind == "bool":
        if isinstance(raw, bool):
            value = raw
        elif isinstance(raw, str) and raw.strip().lower() in TRUE_WORDS:
            value = True
        elif isinstance(raw, str) and raw.strip().lower() in FALSE_WORDS:
            value = False
        else:
            raise ValueError(f"expected a boolean, got {raw!r}")
    else:
        if isinstance(raw, str):
            value = [part.strip() for part in raw.split(",") if part.strip()]
        elif isinstance(raw, (list, tuple)):
            value = [str(part) for part in raw]
        else:
            raise ValueError(f"expected a list, got {type(raw).__name__}")
    if field.minimum is not None and kind in ("int", "float") and value < field.minimum:
        raise ValueError(f"must be at least {field.minimum}")
    if field.maximum is not None and kind in ("int", "float") and value > field.maximum:
        raise ValueError(f"must be at most {field.maximum}")
    if field.choices is not None and value not in field.choices:
        raise ValueError(f"must be one of {list(field.choices)}")
    return value


class Schema:
    def __init__(self, fields):
        self.fields = dict(fields)

    def validate(self, values):
        errors = []
        result = {}
        for key in sorted(values):
            if key not in self.fields:
                errors.append(f"{key}: unknown key")
        for key, field in self.fields.items():
            if key in values:
                try:
                    result[key] = coerce(field, values[key])
                except ValueError as exc:
                    errors.append(f"{key}: {exc}")
            elif field.default is not MISSING:
                result[key] = coerce(field, field.default)
            else:
                errors.append(f"{key}: required")
        if errors:
            raise ConfigError(errors)
        return result
