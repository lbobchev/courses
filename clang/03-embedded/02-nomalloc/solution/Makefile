CC     ?= gcc
CFLAGS := -std=c23 -Wall -Wextra -Wpedantic -g
SRC    := mempool.c ringbuf.c
HDR    := mempool.h ringbuf.h

all: nomalloc_demo

nomalloc_demo: $(SRC) main.c $(HDR)
	$(CC) $(CFLAGS) -o $@ $(SRC) main.c

test_nomalloc: $(SRC) tests/test_nomalloc.c $(HDR)
	$(CC) $(CFLAGS) -o $@ $(SRC) tests/test_nomalloc.c

test: test_nomalloc
	./test_nomalloc

asan: CFLAGS += -fsanitize=address,undefined
asan: clean test

clean:
	rm -f nomalloc_demo test_nomalloc

.PHONY: all test asan clean
