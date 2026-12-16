PYTHON ?= python3
export PYTHONDONTWRITEBYTECODE = 1

.PHONY: test clean

test:
	$(PYTHON) run_tests.py

clean:
	find . -name __pycache__ -type d -prune -exec rm -rf {} +
