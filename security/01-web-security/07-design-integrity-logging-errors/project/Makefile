PYTHON ?= python3

.PHONY: test clean

test:
	@PYTHONDONTWRITEBYTECODE=1 $(PYTHON) run_tests.py 2>&1

clean:
	rm -rf __pycache__ tests/__pycache__
