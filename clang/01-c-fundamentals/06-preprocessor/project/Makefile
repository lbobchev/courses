CC = gcc
CFLAGS = -std=c23 -Wall -Wextra -Wpedantic -g
SANITIZE = -fsanitize=address,undefined -fno-omit-frame-pointer

.PHONY: all debug release test asan clean

all: release

debug: CFLAGS += -DLOG_LEVEL=3
debug: demo

release: CFLAGS += -O2 -DLOG_LEVEL=1
release: demo

demo: main.c logger.c logger.h
	$(CC) $(CFLAGS) -o $@ main.c logger.c

test_logger_debug: tests/test_logger.c logger.c logger.h
	$(CC) $(CFLAGS) -DLOG_LEVEL=3 -o $@ tests/test_logger.c logger.c

test_logger_warn: tests/test_logger.c logger.c logger.h
	$(CC) $(CFLAGS) -DLOG_LEVEL=1 -o $@ tests/test_logger.c logger.c

test_macros: tests/test_macros.c util_macros.h
	$(CC) $(CFLAGS) -o $@ tests/test_macros.c

test: test_logger_debug test_logger_warn test_macros
	./test_logger_debug
	./test_logger_warn
	./test_macros

asan: clean
	$(MAKE) test CFLAGS="$(CFLAGS) $(SANITIZE)"

clean:
	rm -f demo test_logger_debug test_logger_warn test_macros *.o
