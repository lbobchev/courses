CC = gcc
CFLAGS = -std=c23 -Wall -Wextra -Werror -g -O1
ASM = stack.s
HELPER = tests/helper.s

all: test_bin

test_bin: tests/test.c $(ASM) $(HELPER)
	$(CC) $(CFLAGS) -no-pie -o $@ tests/test.c $(ASM) $(HELPER)

test: test_bin
	./test_bin

clean:
	rm -f test_bin *.o

.PHONY: all test clean
