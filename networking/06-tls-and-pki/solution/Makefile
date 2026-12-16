PYTHON ?= python3
CERTDIR ?= certs

.PHONY: test certs clean

certs:
	sh certs.sh $(CERTDIR)

test:
	@d=$$(mktemp -d) && trap 'rm -rf "$$d"' EXIT && sh certs.sh "$$d" && CERT_DIR="$$d" $(PYTHON) -B tests/run.py

clean:
	rm -rf certs
	find . -name __pycache__ -type d -prune -exec rm -rf {} +
