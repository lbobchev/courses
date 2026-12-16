CC = gcc
CFLAGS = -std=c23 -Wall -Wextra -Wpedantic -g -pthread
SANITIZE = -fsanitize=address,undefined -fno-omit-frame-pointer
THREAD_SANITIZE = -fsanitize=thread -fno-omit-frame-pointer

.PHONY: all test asan tsan clean

all: thdemo

thdemo: main.c thpool.c thpool.h
	$(CC) $(CFLAGS) -o $@ main.c thpool.c

test_thpool: tests/test_thpool.c thpool.c thpool.h
	$(CC) $(CFLAGS) -o $@ tests/test_thpool.c thpool.c

test: test_thpool thdemo
	./test_thpool
	./thdemo 4 1000 | grep -q 'Sum of squares below 1000 = 332833500 '

asan: clean
	$(MAKE) test CFLAGS="$(CFLAGS) $(SANITIZE)"

tsan: clean
	$(MAKE) test CFLAGS="$(CFLAGS) $(THREAD_SANITIZE)"

clean:
	rm -f thdemo test_thpool *.o
