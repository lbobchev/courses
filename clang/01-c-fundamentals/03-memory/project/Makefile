CC = gcc
CFLAGS = -std=c23 -Wall -Wextra -Wpedantic -g
SANITIZE = -fsanitize=address,undefined -fno-omit-frame-pointer

.PHONY: all test asan valgrind clean

all: demo

demo: main.c vector.c vector.h
	$(CC) $(CFLAGS) -o $@ main.c vector.c

test_vector: tests/test_vector.c vector.c vector.h
	$(CC) $(CFLAGS) -o $@ tests/test_vector.c vector.c

test: test_vector
	./test_vector

asan: clean
	$(MAKE) test CFLAGS="$(CFLAGS) $(SANITIZE)"

valgrind: test_vector
	valgrind --leak-check=full --error-exitcode=1 ./test_vector

clean:
	rm -f demo test_vector *.o
