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
    errors = []
    if "anyOf" in schema:
        branches = [validate(instance, branch, path) for branch in schema["anyOf"]]
        if all(branches):
            errors.append(f"{path}: matches none of the anyOf branches")
    if "type" in schema:
        names = schema["type"] if isinstance(schema["type"], list) else [schema["type"]]
        if not any(_type_ok(instance, name) for name in names):
            return errors + [f"{path}: expected {' or '.join(names)}"]
    if "const" in schema and instance != schema["const"]:
        errors.append(f"{path}: expected the constant {schema['const']!r}")
    if "enum" in schema and instance not in schema["enum"]:
        errors.append(f"{path}: {instance!r} is not one of {schema['enum']}")
    if isinstance(instance, dict):
        properties = schema.get("properties", {})
        for name in schema.get("required", []):
            if name not in instance:
                errors.append(f"{path}.{name}: required property is missing")
        for name, value in instance.items():
            if name in properties:
                errors.extend(validate(value, properties[name], f"{path}.{name}"))
            elif schema.get("additionalProperties") is False:
                errors.append(f"{path}.{name}: unexpected property")
    if isinstance(instance, list):
        if len(instance) < schema.get("minItems", 0):
            errors.append(f"{path}: expected at least {schema['minItems']} items")
        if "items" in schema:
            for index, item in enumerate(instance):
                errors.extend(validate(item, schema["items"], f"{path}[{index}]"))
    if isinstance(instance, str):
        if "minLength" in schema and len(instance) < schema["minLength"]:
            errors.append(f"{path}: shorter than {schema['minLength']} characters")
        if "maxLength" in schema and len(instance) > schema["maxLength"]:
            errors.append(f"{path}: longer than {schema['maxLength']} characters")
        if schema.get("format") == "date" and not _DATE.match(instance):
            errors.append(f"{path}: expected a date in the form YYYY-MM-DD")
    if _type_ok(instance, "number"):
        if "minimum" in schema and instance < schema["minimum"]:
            errors.append(f"{path}: {instance} is below the minimum {schema['minimum']}")
        if "maximum" in schema and instance > schema["maximum"]:
            errors.append(f"{path}: {instance} is above the maximum {schema['maximum']}")
    return errors


def prepare_schema_for_api(schema):
    if isinstance(schema, list):
        return [prepare_schema_for_api(item) for item in schema]
    if not isinstance(schema, dict):
        return schema
    prepared = {}
    removed = []
    for key, value in schema.items():
        if key in UNSUPPORTED_KEYWORDS:
            removed.append(f"{key}={value}")
        elif key == "properties":
            prepared[key] = {name: prepare_schema_for_api(sub) for name, sub in value.items()}
        elif key in ("items", "anyOf", "allOf", "$defs"):
            prepared[key] = (
                {name: prepare_schema_for_api(sub) for name, sub in value.items()}
                if key == "$defs"
                else prepare_schema_for_api(value)
            )
        else:
            prepared[key] = value
    if prepared.get("type") == "object" or "properties" in prepared:
        prepared["additionalProperties"] = False
    if removed:
        note = "Constraints: " + ", ".join(removed) + "."
        existing = prepared.get("description")
        prepared["description"] = f"{existing} {note}" if existing else note
    return prepared
