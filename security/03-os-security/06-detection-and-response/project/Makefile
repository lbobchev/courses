PYTHON ?= python3
export PYTHONDONTWRITEBYTECODE = 1

.PHONY: test demo clean

test:
	$(PYTHON) tests/run.py

demo:
	-$(PYTHON) -m logwatch --format text --auth fixtures/auth.log --audit fixtures/audit.log

clean:
	find . -name __pycache__ -type d -prune -exec rm -rf {} +
