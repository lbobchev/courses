CC = gcc
CFLAGS = -std=c23 -Wall -Wextra -Wpedantic -g
SANITIZE = -fsanitize=address,undefined -fno-omit-frame-pointer

.PHONY: all test asan clean preprocess assembly object

all: hello

hello: hello.o greet.o
	$(CC) $(CFLAGS) -o $@ $^

%.o: %.c greet.h
	$(CC) $(CFLAGS) -c -o $@ $<

test_greet: tests/test_greet.c greet.c greet.h
	$(CC) $(CFLAGS) -o $@ tests/test_greet.c greet.c

test: hello test_greet
	./test_greet
	sh tests/run.sh ./hello

asan: clean
	$(MAKE) test CFLAGS="$(CFLAGS) $(SANITIZE)"

preprocess:
	$(CC) $(CFLAGS) -E hello.c -o hello.i

assembly:
	$(CC) $(CFLAGS) -S hello.c -o hello.s

object:
	$(CC) $(CFLAGS) -c hello.c -o hello.o

clean:
	rm -f hello test_greet *.o *.i *.s
