PYTHON ?= python3

.PHONY: test clean

test:
	$(PYTHON) -B tests/run.py

clean:
	find . -name __pycache__ -type d -prune -exec rm -rf {} +
