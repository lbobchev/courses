import re

UNSUPPORTED_KEYWORDS = ("minimum", "maximum", "multipleOf", "minLength", "maxLength")
_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def _type_ok(value, name):
    if name == "object":
        return isinstance(value, dict)
    if name == "array":
        return isinstance(value, list)
    if name == "string":
        return isinstance(value, str)
    if name == "boolean":
        return isinstance(value, bool)
    if name == "null":
        return value is None
    if name == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if name == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    return False


def validate(instance, schema, path="$"):
    # TODO(1): return a list of error strings. Use the form "$.name: message" and reuse _type_ok.
    # Check: anyOf, type (a string or a list), const, enum, required, properties, additionalProperties false,
    # minItems, items, minLength, maxLength, format date, minimum, maximum. Collect all errors.
    raise NotImplementedError("TODO(1)")


def prepare_schema_for_api(schema):
    # TODO(2): return a copy of the schema that the API accepts.
    # Remove the keywords in UNSUPPORTED_KEYWORDS at every depth, set additionalProperties to false on every
    # object, and append "Constraints: key=value, key=value." to the description of the schema that lost keywords.
    raise NotImplementedError("TODO(2)")
