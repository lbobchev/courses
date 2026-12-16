import os
import sys
import unittest

here = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.getcwd())
suite = unittest.defaultTestLoader.discover(here, pattern="test_*.py")
result = unittest.TextTestRunner(verbosity=1).run(suite)
failed = {getattr(test, "test_case", test).id() for test, _ in result.failures + result.errors}
print(f"{result.testsRun - len(failed)} passed, {len(failed)} failed")
sys.exit(1 if failed else 0)
