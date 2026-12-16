import os
import shutil
import tempfile
import unittest

from cfgkit import Config, ConfigError, Field, MASK, Schema, Secret

SCHEMA = Schema(
    {
        "port": Field("int", default=8080),
        "log_level": Field("str", default="info", choices=("debug", "info", "warn")),
        "db.host": Field("str", default="localhost"),
        "db.password": Field("secret"),
    }
)

BASE = 'port = 9000\n[db]\nhost = "db.internal"\npassword = "example-not-a-real-secret"\n'


class ConfigTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.path = os.path.join(self.dir, "app.toml")
        self.write(BASE)

    def tearDown(self):
        shutil.rmtree(self.dir)

    def write(self, text):
        with open(self.path, "w", encoding="utf-8") as handle:
            handle.write(text)

    def test_layers_defaults_file_environment(self):
        config = Config(SCHEMA, self.path, environ={"APP_LOG_LEVEL": "debug", "APP_PORT": "9100"})
        config.load()
        self.assertEqual(config.get("log_level"), "debug")
        self.assertEqual(config.get("port"), 9100)
        self.assertEqual(config.get("db.host"), "db.internal")

    def test_default_applies_when_no_layer_sets_a_value(self):
        config = Config(SCHEMA, self.path, environ={})
        config.load()
        self.assertEqual(config.get("log_level"), "info")

    def test_invalid_value_fails_at_load(self):
        config = Config(SCHEMA, self.path, environ={"APP_LOG_LEVEL": "loud"})
        with self.assertRaises(ConfigError):
            config.load()

    def test_secrets_do_not_print(self):
        config = Config(SCHEMA, self.path, environ={})
        config.load()
        self.assertIsInstance(config.get("db.password"), Secret)
        self.assertNotIn("example-not-a-real-secret", repr(config.snapshot()))
        self.assertEqual(config.safe_dict()["db.password"], MASK)

    def test_reload_picks_up_a_changed_file(self):
        config = Config(SCHEMA, self.path, environ={})
        config.load()
        self.assertFalse(config.reload_if_changed())
        self.write(BASE.replace("9000", "9001"))
        self.assertTrue(config.reload_if_changed())
        self.assertEqual(config.get("port"), 9001)
        self.assertFalse(config.reload_if_changed())

    def test_bad_reload_keeps_the_old_values(self):
        config = Config(SCHEMA, self.path, environ={})
        config.load()
        self.write(BASE.replace("9000", '"not-a-number"'))
        self.assertFalse(config.reload_if_changed())
        self.assertEqual(config.get("port"), 9000)
        self.assertIn("port", config.last_error)
        self.write(BASE.replace("9000", "9002"))
        self.assertTrue(config.reload_if_changed())
        self.assertIsNone(config.last_error)

    def test_broken_toml_keeps_the_old_values(self):
        config = Config(SCHEMA, self.path, environ={})
        config.load()
        self.write("port = = 1")
        self.assertFalse(config.reload_if_changed())
        self.assertEqual(config.get("port"), 9000)

    def test_missing_file_on_reload_keeps_the_old_values(self):
        config = Config(SCHEMA, self.path, environ={})
        config.load()
        os.remove(self.path)
        self.assertFalse(config.reload_if_changed())
        self.assertEqual(config.get("port"), 9000)


if __name__ == "__main__":
    unittest.main()
