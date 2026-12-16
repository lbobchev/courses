CC      ?= gcc
CFLAGS  := -std=c23 -Wall -Wextra -Wpedantic -g
LABFLAGS := -fno-stack-protector -no-pie -O0

all: vuln_fmt vuln_fmt_fixed

vuln_fmt: vuln_fmt.c
	$(CC) $(CFLAGS) $(LABFLAGS) -o $@ $<

vuln_fmt_fixed: vuln_fmt_fixed.c
	$(CC) $(CFLAGS) -o $@ $<

test: all
	tests/run.sh

clean:
	rm -f vuln_fmt vuln_fmt_fixed

.PHONY: all test clean
