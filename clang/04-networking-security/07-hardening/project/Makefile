CC      ?= gcc
WARN    := -std=c23 -Wall -Wextra -Wpedantic -g

LAB     := -O0 -U_FORTIFY_SOURCE -fno-stack-protector -no-pie -z execstack
CANARY  := -O0 -U_FORTIFY_SOURCE -fstack-protector-strong -no-pie
# TODO(1): add the stack canary flag: -fstack-protector-strong
STACK   :=
# TODO(2): add -O2 -D_FORTIFY_SOURCE=3
FORTIFY := -O2
# TODO(3): add the position-independent executable flags: -fPIE -pie
PIE     := -no-pie
# TODO(4): add full RELRO and a non-executable stack: -Wl,-z,relro,-z,now -Wl,-z,noexecstack
LINK    :=
# TODO(5): add -fcf-protection=full -fstack-clash-protection
CET     :=
HARDEN  := $(STACK) $(FORTIFY) $(PIE) $(LINK) $(CET)

VULN_WARN := -Wno-stringop-overflow -Wno-array-bounds -Wno-attribute-warning

all: vuln_lab vuln_canary vuln_hard vuln_hard.o

vuln_lab: vuln_harden.c
	$(CC) $(WARN) $(VULN_WARN) $(LAB) -o $@ $<

vuln_canary: vuln_harden.c
	$(CC) $(WARN) $(VULN_WARN) $(CANARY) -o $@ $<

vuln_hard: vuln_harden.c
	$(CC) $(WARN) $(VULN_WARN) $(HARDEN) -o $@ $<

vuln_hard.o: vuln_harden.c
	$(CC) $(WARN) $(VULN_WARN) $(HARDEN) -c -o $@ $<

test_input: tests/test_input.c safe_input.c safe_input.h
	$(CC) $(WARN) $(HARDEN) -o $@ tests/test_input.c safe_input.c

safe_demo: safe_demo.c safe_input.c safe_input.h
	$(CC) $(WARN) $(HARDEN) -o $@ safe_demo.c safe_input.c

check: vuln_hard vuln_hard.o
	@readelf -h vuln_hard | grep Type
	@readelf -lW vuln_hard | grep -E 'GNU_STACK|GNU_RELRO'
	@readelf -d vuln_hard | grep -E 'BIND_NOW|FLAGS'
	@readelf -sW vuln_hard | grep -E '__stack_chk_fail|_chk'
	@readelf -n vuln_hard.o | grep -E 'IBT|SHSTK'

test: all test_input safe_demo
	tests/run.sh

clean:
	rm -f vuln_lab vuln_canary vuln_hard vuln_hard.o test_input safe_demo

.PHONY: all check test clean
