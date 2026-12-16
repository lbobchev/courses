import os
import sys
import unittest

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)

suite = unittest.defaultTestLoader.discover(os.path.join(ROOT, "tests"))
result = unittest.TextTestRunner(verbosity=1, stream=sys.stderr).run(suite)
bad = {getattr(t, "test_case", t).id() for t, _ in result.failures + result.errors}
failed = len(bad)
passed = result.testsRun - failed - len(result.skipped)
sys.stderr.flush()
print(f"{passed} passed, {failed} failed", flush=True)
sys.exit(1 if failed else 0)
