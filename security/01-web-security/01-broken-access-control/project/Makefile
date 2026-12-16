PYTHON ?= python3

.PHONY: test clean

test:
	PYTHONDONTWRITEBYTECODE=1 $(PYTHON) tests/run.py

clean:
	find . -name __pycache__ -type d -prune -exec rm -rf {} +
