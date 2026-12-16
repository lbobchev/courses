import unittest

from schema import prepare_schema_for_api, validate

TICKET = {
    "type": "object",
    "properties": {
        "title": {"type": "string", "minLength": 3},
        "priority": {"type": "string", "enum": ["low", "high"]},
        "quantity": {"type": "integer", "minimum": 1, "maximum": 10},
        "tags": {"type": "array", "items": {"type": "string"}, "minItems": 1},
        "due": {"type": "string", "format": "date"},
        "owner": {"anyOf": [{"type": "string"}, {"type": "null"}]},
    },
    "required": ["title", "priority", "quantity"],
    "additionalProperties": False,
}
VALID = {"title": "Fix login", "priority": "high", "quantity": 2}


class ValidateTests(unittest.TestCase):
    def test_valid_instance_has_no_errors(self):
        self.assertEqual(validate(VALID, TICKET), [])

    def test_missing_required_property_is_named(self):
        errors = validate({"title": "Fix login", "priority": "high"}, TICKET)
        self.assertEqual(errors, ["$.quantity: required property is missing"])

    def test_wrong_type_stops_further_checks_on_that_value(self):
        errors = validate({**VALID, "quantity": "2"}, TICKET)
        self.assertEqual(errors, ["$.quantity: expected integer"])

    def test_boolean_is_not_an_integer(self):
        self.assertEqual(validate(True, {"type": "integer"}), ["$: expected integer"])

    def test_integer_is_a_number_but_not_the_reverse(self):
        self.assertEqual(validate(3, {"type": "number"}), [])
        self.assertEqual(validate(3.5, {"type": "integer"}), ["$: expected integer"])

    def test_enum_violation(self):
        errors = validate({**VALID, "priority": "urgent"}, TICKET)
        self.assertEqual(len(errors), 1)
        self.assertTrue(errors[0].startswith("$.priority:"))

    def test_additional_property_is_rejected(self):
        errors = validate({**VALID, "extra": 1}, TICKET)
        self.assertEqual(errors, ["$.extra: unexpected property"])

    def test_numeric_and_length_bounds(self):
        self.assertEqual(len(validate({**VALID, "quantity": 0}, TICKET)), 1)
        self.assertEqual(len(validate({**VALID, "quantity": 11}, TICKET)), 1)
        self.assertEqual(len(validate({**VALID, "title": "ab"}, TICKET)), 1)

    def test_array_items_and_min_items(self):
        errors = validate({**VALID, "tags": ["a", 2]}, TICKET)
        self.assertEqual(errors, ["$.tags[1]: expected string"])
        self.assertEqual(validate({**VALID, "tags": []}, TICKET), ["$.tags: expected at least 1 items"])

    def test_date_format(self):
        self.assertEqual(validate({**VALID, "due": "2026-12-16"}, TICKET), [])
        self.assertEqual(len(validate({**VALID, "due": "16.12.2026"}, TICKET)), 1)

    def test_any_of_accepts_null_and_rejects_number(self):
        self.assertEqual(validate({**VALID, "owner": None}, TICKET), [])
        self.assertEqual(validate({**VALID, "owner": "ana"}, TICKET), [])
        self.assertEqual(len(validate({**VALID, "owner": 5}, TICKET)), 1)

    def test_type_list(self):
        schema = {"type": ["string", "null"]}
        self.assertEqual(validate(None, schema), [])
        self.assertEqual(validate(1, schema), ["$: expected string or null"])

    def test_const(self):
        self.assertEqual(len(validate("b", {"const": "a"})), 1)

    def test_collects_all_errors(self):
        errors = validate({"title": "ab", "priority": "x", "quantity": 99}, TICKET)
        self.assertEqual(len(errors), 3)


class PrepareSchemaTests(unittest.TestCase):
    def setUp(self):
        self.original = {
            "type": "object",
            "properties": {
                "quantity": {"type": "integer", "minimum": 1, "description": "How many."},
                "title": {"type": "string", "maxLength": 80},
                "rows": {
                    "type": "array",
                    "items": {"type": "object", "properties": {"n": {"type": "number", "maximum": 5}}},
                },
            },
            "required": ["quantity"],
        }

    def test_unsupported_keywords_are_removed_everywhere(self):
        text = repr(prepare_schema_for_api(self.original))
        for keyword in ("minimum", "maximum", "maxLength", "minLength", "multipleOf"):
            self.assertNotIn(f"'{keyword}'", text)

    def test_removed_constraints_move_into_the_description(self):
        prepared = prepare_schema_for_api(self.original)
        self.assertEqual(prepared["properties"]["quantity"]["description"], "How many. Constraints: minimum=1.")
        self.assertEqual(prepared["properties"]["title"]["description"], "Constraints: maxLength=80.")

    def test_every_object_gets_additional_properties_false(self):
        prepared = prepare_schema_for_api(self.original)
        self.assertIs(prepared["additionalProperties"], False)
        self.assertIs(prepared["properties"]["rows"]["items"]["additionalProperties"], False)

    def test_input_is_not_modified(self):
        before = repr(self.original)
        prepare_schema_for_api(self.original)
        self.assertEqual(repr(self.original), before)

    def test_supported_keywords_stay(self):
        schema = {"type": "object", "properties": {"d": {"type": "string", "format": "date", "enum": ["a"]}}}
        prepared = prepare_schema_for_api(schema)
        self.assertEqual(prepared["properties"]["d"], schema["properties"]["d"])
