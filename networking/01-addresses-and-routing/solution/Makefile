export PYTHONDONTWRITEBYTECODE := 1
export PYTHONPATH := .

.PHONY: test clean

test:
	@out=$$(mktemp); python3 -m unittest discover -s tests >$$out 2>&1; rc=$$?; cat $$out; \
	ran=$$(sed -n 's/^Ran \([0-9]*\) test.*/\1/p' $$out); \
	bad=0; for n in $$(sed -n 's/^FAILED (\(.*\))/\1/p' $$out | grep -o '[0-9][0-9]*'); do bad=$$((bad+n)); done; \
	rm -f $$out; ran=$${ran:-0}; echo "$$((ran-bad)) passed, $$bad failed"; exit $$rc

clean:
	find . -name __pycache__ -type d -prune -exec rm -rf {} +
