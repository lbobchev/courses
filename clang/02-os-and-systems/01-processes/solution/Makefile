CC = gcc
CFLAGS = -std=c23 -Wall -Wextra -Wpedantic -g
SANITIZE = -fsanitize=address,undefined -fno-omit-frame-pointer

.PHONY: all test asan clean

all: processes

processes: processes.c procs.c procs.h
	$(CC) $(CFLAGS) -o $@ processes.c procs.c

test_procs: tests/test_procs.c procs.c procs.h
	$(CC) $(CFLAGS) -o $@ tests/test_procs.c procs.c

test: test_procs
	./test_procs

asan: clean
	$(MAKE) test CFLAGS="$(CFLAGS) $(SANITIZE)"

clean:
	rm -f processes demo test_procs *.o
