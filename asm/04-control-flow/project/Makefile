CC = gcc
CFLAGS = -std=c23 -Wall -Wextra -Werror -g -O1
ASM = control.s

all: test_bin

test_bin: tests/test.c $(ASM)
	$(CC) $(CFLAGS) -no-pie -o $@ tests/test.c $(ASM)

test: test_bin
	./test_bin

clean:
	rm -f test_bin *.o

.PHONY: all test clean
