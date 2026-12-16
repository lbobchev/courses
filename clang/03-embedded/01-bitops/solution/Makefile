CC      ?= gcc
CFLAGS  := -std=c23 -Wall -Wextra -Wpedantic -g
SRC     := crc32.c

all: crc32_demo

crc32_demo: $(SRC) main.c crc32.h
	$(CC) $(CFLAGS) -o $@ $(SRC) main.c

test_crc32: $(SRC) tests/test_crc32.c crc32.h
	$(CC) $(CFLAGS) -o $@ $(SRC) tests/test_crc32.c

test: test_crc32
	./test_crc32

asan: CFLAGS += -fsanitize=address,undefined
asan: clean test

clean:
	rm -f crc32_demo test_crc32

.PHONY: all test asan clean
