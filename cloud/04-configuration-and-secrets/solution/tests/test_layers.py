import unittest

from cfgkit import env_layer, flatten, merge_layers


class LayerTests(unittest.TestCase):
    def test_flatten_nested_tables(self):
        nested = {"port": 1, "db": {"host": "h", "pool": {"size": 5}}}
        self.assertEqual(flatten(nested), {"port": 1, "db.host": "h", "db.pool.size": 5})

    def test_flatten_keeps_lists_as_values(self):
        self.assertEqual(flatten({"a": {"b": [1, 2]}}), {"a.b": [1, 2]})

    def test_later_layer_wins(self):
        merged = merge_layers({"a": 1, "b": 1}, {"b": 2}, {"b": 3, "c": 3})
        self.assertEqual(merged, {"a": 1, "b": 3, "c": 3})

    def test_merge_does_not_change_inputs(self):
        first = {"a": 1}
        merge_layers(first, {"a": 2})
        self.assertEqual(first, {"a": 1})

    def test_env_layer_maps_names(self):
        environ = {
            "APP_PORT": "9000",
            "APP_DB__HOST": "db.internal",
            "APP_LOG_LEVEL": "debug",
            "OTHER_PORT": "1",
            "APP_": "ignored",
            "PATH": "/bin",
        }
        self.assertEqual(
            env_layer(environ, "APP_"),
            {"port": "9000", "db.host": "db.internal", "log_level": "debug"},
        )


if __name__ == "__main__":
    unittest.main()
