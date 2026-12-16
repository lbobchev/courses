import io
import logging
import pickle
import unittest

from cfgkit import MASK, RedactingFilter, Secret, mask_text

VALUE = "example-not-a-real-secret"


class SecretTests(unittest.TestCase):
    def test_repr_is_masked(self):
        self.assertNotIn(VALUE, repr(Secret(VALUE)))
        self.assertIn(MASK, repr(Secret(VALUE)))

    def test_str_and_format_are_masked(self):
        secret = Secret(VALUE)
        self.assertEqual(str(secret), MASK)
        self.assertEqual(f"{secret}", MASK)
        self.assertEqual(f"{secret:>12}", MASK.rjust(12))

    def test_container_repr_is_masked(self):
        self.assertNotIn(VALUE, repr({"password": Secret(VALUE)}))

    def test_reveal_returns_the_value(self):
        self.assertEqual(Secret(VALUE).reveal(), VALUE)

    def test_pickle_is_refused(self):
        with self.assertRaises(TypeError):
            pickle.dumps(Secret(VALUE))

    def test_equality_compares_values(self):
        self.assertEqual(Secret("a"), Secret("a"))
        self.assertNotEqual(Secret("a"), Secret("b"))
        self.assertNotEqual(Secret("a"), "a")


class MaskTextTests(unittest.TestCase):
    def test_masks_every_secret(self):
        text = "user=bob pass=hunter2 token=abcdef"
        masked = mask_text(text, [Secret("hunter2"), "abcdef"])
        self.assertEqual(masked, f"user=bob pass={MASK} token={MASK}")

    def test_masks_the_longer_value_first(self):
        masked = mask_text("key=abcdef", ["abc", "abcdef"])
        self.assertEqual(masked, f"key={MASK}")

    def test_ignores_empty_values(self):
        self.assertEqual(mask_text("plain text", [Secret("")]), "plain text")

    def test_logging_filter_masks_message_and_arguments(self):
        stream = io.StringIO()
        handler = logging.StreamHandler(stream)
        handler.addFilter(RedactingFilter(lambda: [Secret(VALUE)]))
        logger = logging.getLogger("test_secret_filter")
        logger.setLevel(logging.INFO)
        logger.addHandler(handler)
        try:
            logger.info("connect with %s", VALUE)
            logger.info("literal %s" % VALUE)
        finally:
            logger.removeHandler(handler)
        output = stream.getvalue()
        self.assertNotIn(VALUE, output)
        self.assertEqual(output.count(MASK), 2)


if __name__ == "__main__":
    unittest.main()
