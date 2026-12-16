CC = gcc
CFLAGS = -std=c23 -Wall -Wextra -Wpedantic -g
SANITIZE = -fsanitize=address,undefined -fno-omit-frame-pointer

.PHONY: all test asan clean

all: signals

signals: signals.c sigutil.c sigutil.h
	$(CC) $(CFLAGS) -o $@ signals.c sigutil.c

test_signals: tests/test_signals.c sigutil.c sigutil.h
	$(CC) $(CFLAGS) -o $@ tests/test_signals.c sigutil.c

test: test_signals signals
	./test_signals; unit=$$?; sh tests/run.sh; script=$$?; exit $$((unit | script))

asan: clean
	$(MAKE) test CFLAGS="$(CFLAGS) $(SANITIZE)"

clean:
	rm -f signals test_signals *.o out.tmp
