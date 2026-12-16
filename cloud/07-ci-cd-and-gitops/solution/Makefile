PYTHON ?= python3

test:
	PYTHONDONTWRITEBYTECODE=1 $(PYTHON) tests/run_tests.py

clean:
	find . -name __pycache__ -type d -prune -exec rm -rf {} +

deps:
	$(PYTHON) -m pip install -r requirements.txt

audit:
	$(PYTHON) -m pipekit workflows/deploy.yml
