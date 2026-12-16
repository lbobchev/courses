import unittest

from app.config import Config, ConfigError


class ConfigTest(unittest.TestCase):
    def test_defaults(self):
        config = Config.from_env({})
        self.assertEqual(config.service_name, "demo")
        self.assertEqual(config.host, "127.0.0.1")
        self.assertEqual(config.port, 8080)
        self.assertEqual(config.log_level, "INFO")
        self.assertEqual(config.shutdown_grace_seconds, 10.0)
        self.assertEqual(config.drain_delay_seconds, 0.0)

    def test_reads_values_from_environment(self):
        env = {
            "APP_SERVICE_NAME": "orders",
            "APP_HOST": "0.0.0.0",
            "APP_PORT": "9000",
            "APP_LOG_LEVEL": "debug",
            "APP_SHUTDOWN_GRACE_SECONDS": "2.5",
            "APP_DRAIN_DELAY_SECONDS": "1",
        }
        config = Config.from_env(env)
        self.assertEqual(config.service_name, "orders")
        self.assertEqual(config.host, "0.0.0.0")
        self.assertEqual(config.port, 9000)
        self.assertEqual(config.log_level, "DEBUG")
        self.assertEqual(config.shutdown_grace_seconds, 2.5)
        self.assertEqual(config.drain_delay_seconds, 1.0)

    def test_port_zero_is_valid(self):
        self.assertEqual(Config.from_env({"APP_PORT": "0"}).port, 0)

    def test_port_must_be_integer(self):
        with self.assertRaises(ConfigError) as caught:
            Config.from_env({"APP_PORT": "abc"})
        self.assertEqual(caught.exception.errors, ["APP_PORT: must be an integer"])

    def test_port_range(self):
        with self.assertRaises(ConfigError) as caught:
            Config.from_env({"APP_PORT": "70000"})
        self.assertEqual(caught.exception.errors, ["APP_PORT: must be between 0 and 65535"])

    def test_log_level_is_validated(self):
        with self.assertRaises(ConfigError) as caught:
            Config.from_env({"APP_LOG_LEVEL": "LOUD"})
        self.assertEqual(caught.exception.errors, ["APP_LOG_LEVEL: must be one of DEBUG, INFO, WARNING, ERROR"])

    def test_grace_must_be_positive_number(self):
        for value in ("0", "-1", "nan", "inf", "soon"):
            with self.subTest(value=value):
                with self.assertRaises(ConfigError):
                    Config.from_env({"APP_SHUTDOWN_GRACE_SECONDS": value})

    def test_empty_service_name_is_rejected(self):
        with self.assertRaises(ConfigError) as caught:
            Config.from_env({"APP_SERVICE_NAME": "  "})
        self.assertEqual(caught.exception.errors, ["APP_SERVICE_NAME: must not be empty"])

    def test_all_errors_are_reported_together(self):
        with self.assertRaises(ConfigError) as caught:
            Config.from_env({"APP_PORT": "x", "APP_LOG_LEVEL": "LOUD", "APP_DRAIN_DELAY_SECONDS": "-5"})
        self.assertEqual(len(caught.exception.errors), 3)

    def test_config_is_immutable(self):
        config = Config.from_env({})
        with self.assertRaises(Exception):
            config.port = 1


if __name__ == "__main__":
    unittest.main()
