PYTHON ?= python3
export PYTHONDONTWRITEBYTECODE = 1

.PHONY: test demo clean

test:
	$(PYTHON) tests/run.py

demo:
	-$(PYTHON) -m baselinediff --format text fixtures/windows-baseline.json fixtures/windows-export-drift.json

clean:
	find . -name __pycache__ -type d -prune -exec rm -rf {} +
