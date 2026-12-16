CC = gcc
CFLAGS = -std=c23 -Wall -Wextra -Wpedantic -g
SANITIZE = -fsanitize=address,undefined -fno-omit-frame-pointer

.PHONY: all test asan clean

all: demo

demo: main.c hexdump.c hexdump.h
	$(CC) $(CFLAGS) -o $@ main.c hexdump.c

test_hexdump: tests/test_hexdump.c hexdump.c hexdump.h
	$(CC) $(CFLAGS) -o $@ tests/test_hexdump.c hexdump.c

test: test_hexdump
	./test_hexdump

asan: clean
	$(MAKE) test CFLAGS="$(CFLAGS) $(SANITIZE)"

clean:
	rm -f demo test_hexdump *.o
