CC = gcc
CFLAGS = -std=c23 -Wall -Wextra -Wpedantic -g
SANITIZE = -fsanitize=address,undefined -fno-omit-frame-pointer

.PHONY: all test asan clean

all: pipes

pipes: pipes.c pipeutil.c pipeutil.h
	$(CC) $(CFLAGS) -o $@ pipes.c pipeutil.c

test_pipes: tests/test_pipes.c pipeutil.c pipeutil.h
	$(CC) $(CFLAGS) -o $@ tests/test_pipes.c pipeutil.c

test: test_pipes
	./test_pipes

asan: clean
	$(MAKE) test CFLAGS="$(CFLAGS) $(SANITIZE)"

clean:
	rm -f pipes test_pipes *.o
