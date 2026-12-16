.PHONY: test clean

test:
	PYTHONDONTWRITEBYTECODE=1 python3 tests/run.py

clean:
	find . -name __pycache__ -type d -prune -exec rm -rf {} +
