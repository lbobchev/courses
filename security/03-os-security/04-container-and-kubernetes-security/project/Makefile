PYTHON ?= python3
export PYTHONDONTWRITEBYTECODE = 1

.PHONY: test check clean

test:
	$(PYTHON) tests/run.py

check:
	$(PYTHON) -m policycheck --fail-on high samples/Dockerfile.good samples/pod-restricted.yaml

clean:
	find . -name __pycache__ -type d -prune -exec rm -rf {} +
