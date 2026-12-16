import sys
import unittest
from pathlib import Path

root = Path(__file__).resolve().parent.parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(root / "src"))
sys.path.insert(0, str(root / "sample"))

suite = unittest.defaultTestLoader.discover(str(root / "tests"), top_level_dir=str(root / "tests"))
result = unittest.TextTestRunner(verbosity=1).run(suite)
failed_ids = {test.id().split(" ", 1)[0] for test, _ in result.failures + result.errors}
failed = len(failed_ids)
passed = result.testsRun - len(result.skipped) - failed
print(f"{passed} passed, {failed} failed")
sys.exit(1 if failed else 0)
