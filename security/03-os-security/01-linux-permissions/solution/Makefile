.PHONY: test clean

test:
	@PYTHONDONTWRITEBYTECODE=1 python3 tests/run_tests.py

clean:
	@find . -name __pycache__ -type d -prune -exec rm -rf {} +
