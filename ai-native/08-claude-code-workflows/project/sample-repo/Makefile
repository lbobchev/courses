PYTHON ?= python3

test:
	$(PYTHON) -B -m unittest discover -s tests

clean:
	find . -name __pycache__ -type d -prune -exec rm -rf {} +
