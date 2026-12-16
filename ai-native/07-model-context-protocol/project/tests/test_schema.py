import unittest

from mcpserver.schema import validate

SCHEMA = {
    "type": "object",
    "properties": {
        "name": {"type": "string", "minLength": 2, "maxLength": 5},
        "count": {"type": "integer", "minimum": 1, "maximum": 10},
        "ratio": {"type": "number"},
        "flag": {"type": "boolean"},
        "mode": {"type": "string", "enum": ["a", "b"]},
        "tags": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["name"],
    "additionalProperties": False,
}


class SchemaTests(unittest.TestCase):
    def test_valid_value_has_no_errors(self):
        self.assertEqual(validate(SCHEMA, {"name": "abc", "count": 3, "ratio": 0.5, "flag": True, "mode": "a", "tags": ["x"]}), [])

    def test_required_property(self):
        self.assertEqual(validate(SCHEMA, {}), ["$.name: is required"])

    def test_wrong_type(self):
        self.assertEqual(validate(SCHEMA, {"name": 5}), ["$.name: expected string"])

    def test_bool_is_not_an_integer_or_a_number(self):
        self.assertEqual(validate(SCHEMA, {"name": "abc", "count": True}), ["$.count: expected integer"])
        self.assertEqual(validate(SCHEMA, {"name": "abc", "ratio": False}), ["$.ratio: expected number"])

    def test_integer_is_a_number_and_float_is_not_an_integer(self):
        self.assertEqual(validate(SCHEMA, {"name": "abc", "ratio": 2}), [])
        self.assertEqual(validate(SCHEMA, {"name": "abc", "count": 2.5}), ["$.count: expected integer"])

    def test_bounds(self):
        self.assertEqual(validate(SCHEMA, {"name": "abc", "count": 0}), ["$.count: must be at least 1"])
        self.assertEqual(validate(SCHEMA, {"name": "abc", "count": 11}), ["$.count: must be at most 10"])

    def test_length(self):
        self.assertEqual(validate(SCHEMA, {"name": "a"}), ["$.name: must have at least 2 characters"])
        self.assertEqual(validate(SCHEMA, {"name": "abcdef"}), ["$.name: must have at most 5 characters"])

    def test_enum(self):
        self.assertEqual(validate(SCHEMA, {"name": "abc", "mode": "z"}), ["$.mode: must be one of ['a', 'b']"])

    def test_additional_properties_false(self):
        self.assertEqual(validate(SCHEMA, {"name": "abc", "extra": 1}), ["$.extra: is not allowed"])

    def test_array_items_report_the_index(self):
        self.assertEqual(validate(SCHEMA, {"name": "abc", "tags": ["x", 2]}), ["$.tags[1]: expected string"])

    def test_non_object_value(self):
        self.assertEqual(validate(SCHEMA, "text"), ["$: expected object"])

    def test_several_errors_are_all_reported(self):
        errors = validate(SCHEMA, {"count": 99, "extra": 1})
        self.assertEqual(len(errors), 3)


if __name__ == "__main__":
    unittest.main()
