CC = gcc
CFLAGS = -std=c23 -Wall -Wextra -Werror -g -O1
ASM = hand.s

all: test_bin

test_bin: tests/test.c $(ASM)
	$(CC) $(CFLAGS) -no-pie -o $@ tests/test.c $(ASM)

test: test_bin
	sh tests/run.sh

asm:
	$(CC) -S -masm=intel -fno-asynchronous-unwind-tables -fno-pic -fcf-protection=none -fno-ident -O0 funcs.c -o compiled/funcs_O0.s
	$(CC) -S -masm=intel -fno-asynchronous-unwind-tables -fno-pic -fcf-protection=none -fno-ident -O2 funcs.c -o compiled/funcs_O2.s

clean:
	rm -f test_bin *.o

.PHONY: all test clean asm
