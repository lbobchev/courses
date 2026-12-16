CC ?= gcc
CFLAGS = -std=c23 -Wall -Wextra -Wpedantic -O2

.PHONY: all test clean

all: sandbox

sandbox: main.c sandbox.c sandbox.h
	$(CC) $(CFLAGS) -o $@ main.c sandbox.c

test: sandbox
	@PYTHONDONTWRITEBYTECODE=1 python3 tests/run_tests.py

clean:
	@rm -f sandbox
	@find . -name __pycache__ -type d -prune -exec rm -rf {} +
