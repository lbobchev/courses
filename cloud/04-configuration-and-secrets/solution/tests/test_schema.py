import unittest

from cfgkit import ConfigError, Field, Schema, Secret
from cfgkit.schema import coerce


class CoerceTests(unittest.TestCase):
    def test_int_from_text(self):
        self.assertEqual(coerce(Field("int"), " 42 "), 42)

    def test_int_rejects_text_and_bool(self):
        with self.assertRaises(ValueError):
            coerce(Field("int"), "4x")
        with self.assertRaises(ValueError):
            coerce(Field("int"), True)

    def test_float_from_text(self):
        self.assertEqual(coerce(Field("float"), "0.25"), 0.25)

    def test_bool_words(self):
        for word in ("1", "true", "YES", "On"):
            self.assertIs(coerce(Field("bool"), word), True)
        for word in ("0", "false", "No", "off"):
            self.assertIs(coerce(Field("bool"), word), False)
        with self.assertRaises(ValueError):
            coerce(Field("bool"), "maybe")

    def test_list_from_comma_text(self):
        self.assertEqual(coerce(Field("list"), "a, b,,c"), ["a", "b", "c"])
        self.assertEqual(coerce(Field("list"), ["a", 1]), ["a", "1"])

    def test_secret_wraps_value(self):
        value = coerce(Field("secret"), "abc")
        self.assertIsInstance(value, Secret)
        self.assertEqual(value.reveal(), "abc")

    def test_range_and_choices(self):
        with self.assertRaises(ValueError):
            coerce(Field("int", minimum=1), "0")
        with self.assertRaises(ValueError):
            coerce(Field("int", maximum=10), "11")
        with self.assertRaises(ValueError):
            coerce(Field("str", choices=("a", "b")), "c")
        self.assertEqual(coerce(Field("str", choices=("a", "b")), "a"), "a")


class SchemaTests(unittest.TestCase):
    def setUp(self):
        self.schema = Schema(
            {
                "port": Field("int", default=8080, minimum=1, maximum=65535),
                "db.host": Field("str"),
                "db.password": Field("secret"),
            }
        )

    def test_applies_defaults_and_types(self):
        result = self.schema.validate({"db.host": "h", "db.password": "p"})
        self.assertEqual(result["port"], 8080)
        self.assertEqual(result["db.host"], "h")

    def test_reports_all_errors_at_once(self):
        with self.assertRaises(ConfigError) as ctx:
            self.schema.validate({"port": "99999", "extra": "x"})
        errors = ctx.exception.errors
        self.assertEqual(len(errors), 4)
        self.assertIn("db.host: required", errors)
        self.assertIn("db.password: required", errors)
        self.assertIn("extra: unknown key", errors)
        self.assertTrue(any(e.startswith("port:") for e in errors))

    def test_error_text_never_holds_a_secret_value(self):
        schema = Schema({"token": Field("secret"), "n": Field("int")})
        with self.assertRaises(ConfigError) as ctx:
            schema.validate({"token": "s3cret-value", "n": "x"})
        self.assertNotIn("s3cret-value", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
