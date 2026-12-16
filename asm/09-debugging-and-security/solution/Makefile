CC = gcc
CFLAGS = -std=c23 -Wall -Wextra -Werror -g -O1
ASM = fixme.s tests/harness.s

all: test_bin

test_bin: tests/test.c $(ASM)
	$(CC) $(CFLAGS) -no-pie -o $@ tests/test.c $(ASM)

test: test_bin
	sh tests/run.sh

clean:
	rm -f test_bin *.o

.PHONY: all test clean
