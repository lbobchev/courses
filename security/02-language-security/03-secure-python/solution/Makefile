PYTHON ?= python3

.PHONY: test clean

test:
	PYTHONDONTWRITEBYTECODE=1 $(PYTHON) tools/run_tests.py

clean:
	find . -name __pycache__ -type d -prune -exec rm -rf {} +
