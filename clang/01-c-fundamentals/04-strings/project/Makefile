CC = gcc
CFLAGS = -std=c23 -Wall -Wextra -Wpedantic -g
SANITIZE = -fsanitize=address,undefined -fno-omit-frame-pointer

.PHONY: all test asan clean

all: demo

demo: main.c strutil.c strutil.h
	$(CC) $(CFLAGS) -o $@ main.c strutil.c

test_strutil: tests/test_strutil.c strutil.c strutil.h
	$(CC) $(CFLAGS) -o $@ tests/test_strutil.c strutil.c

test: test_strutil
	./test_strutil

asan: clean
	$(MAKE) test CFLAGS="$(CFLAGS) $(SANITIZE)"

clean:
	rm -f demo test_strutil *.o
