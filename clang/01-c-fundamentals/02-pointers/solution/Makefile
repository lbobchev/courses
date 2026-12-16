CC = gcc
CFLAGS = -std=c23 -Wall -Wextra -Wpedantic -g
SANITIZE = -fsanitize=address,undefined -fno-omit-frame-pointer

.PHONY: all test asan clean

all: demo

demo: main.c ptrs.c ptrs.h
	$(CC) $(CFLAGS) -o $@ main.c ptrs.c

test_ptrs: tests/test_ptrs.c ptrs.c ptrs.h
	$(CC) $(CFLAGS) -o $@ tests/test_ptrs.c ptrs.c

test: test_ptrs
	./test_ptrs

asan: clean
	$(MAKE) test CFLAGS="$(CFLAGS) $(SANITIZE)"

clean:
	rm -f demo test_ptrs *.o
