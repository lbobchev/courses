import sys
import unittest

suite = unittest.defaultTestLoader.discover("tests", top_level_dir=".")
result = unittest.TextTestRunner(stream=sys.stdout, verbosity=1).run(suite)
bad = len(result.failures) + len(result.errors)
passed = result.testsRun - bad - len(result.skipped)
print(f"{passed} passed, {bad} failed")
sys.exit(1 if bad else 0)
