CC = gcc
CFLAGS = -std=c23 -Wall -Wextra -Wpedantic -g
SANITIZE = -fsanitize=address,undefined -fno-omit-frame-pointer

.PHONY: all test asan clean

all: tee

tee: tee.c fdio.c fdio.h
	$(CC) $(CFLAGS) -o $@ tee.c fdio.c

test_fdio: tests/test_fdio.c fdio.c fdio.h
	$(CC) $(CFLAGS) -o $@ tests/test_fdio.c fdio.c

test: test_fdio
	./test_fdio

asan: clean
	$(MAKE) test CFLAGS="$(CFLAGS) $(SANITIZE)"

clean:
	rm -f tee demo test_fdio *.o
