.PHONY: test scan clean

test:
	@python3 -I tools/run_tests.py

scan:
	@python3 -m secretscan --allowlist .secretscan-allow secretscan tests

clean:
	@find . -name __pycache__ -type d -prune -exec rm -rf {} +
