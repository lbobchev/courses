TYPE_CHECKS = {
    "string": lambda v: isinstance(v, str),
    "integer": lambda v: isinstance(v, int) and not isinstance(v, bool),
    "number": lambda v: isinstance(v, (int, float)) and not isinstance(v, bool),
    "boolean": lambda v: isinstance(v, bool),
    "object": lambda v: isinstance(v, dict),
    "array": lambda v: isinstance(v, list),
    "null": lambda v: v is None,
}


def validate(schema, value, path="$"):
    # TODO(2): return a list of error strings such as "$.count: must be at least 1". Support type, enum, minimum, maximum, minLength,
    # maxLength, items, properties, required, and additionalProperties false. A boolean is not an integer and not a number.
    return []
