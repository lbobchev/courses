CC      ?= gcc
CFLAGS  := -std=c23 -Wall -Wextra -Wpedantic -g
LABFLAGS := -fno-stack-protector -no-pie -z execstack -O0

all: vuln vuln_fixed

vuln: vuln.c
	$(CC) $(CFLAGS) $(LABFLAGS) -o $@ $<

vuln_fixed: vuln_fixed.c
	$(CC) $(CFLAGS) -o $@ $<

test: all
	tests/run.sh

clean:
	rm -f vuln vuln_fixed

.PHONY: all test clean
