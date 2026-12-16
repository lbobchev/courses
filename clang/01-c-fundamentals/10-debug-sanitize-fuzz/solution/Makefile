CC = gcc
CFLAGS = -std=c23 -Wall -Wextra -Wpedantic -g
SANITIZE = -fsanitize=address,undefined -fno-omit-frame-pointer
FUZZ_CC = clang
FUZZ_SECONDS = 30

.PHONY: all test asan valgrind fuzz fuzz-run clean

all: demo

demo: main.c parser.c parser.h
	$(CC) $(CFLAGS) -o $@ main.c parser.c

test_parser: tests/test_parser.c parser.c parser.h
	$(CC) $(CFLAGS) -o $@ tests/test_parser.c parser.c

test: test_parser
	./test_parser
	sh tests/check_exercises.sh

asan: clean
	$(CC) $(CFLAGS) $(SANITIZE) -o test_parser tests/test_parser.c parser.c
	./test_parser

valgrind: test_parser
	valgrind --leak-check=full --error-exitcode=1 ./test_parser

build/fuzz_parser: fuzz/fuzz_parser.c parser.c parser.h
	mkdir -p build
	$(FUZZ_CC) -std=c23 -g -O1 -fno-omit-frame-pointer -fsanitize=fuzzer,address,undefined -o $@ fuzz/fuzz_parser.c parser.c

fuzz: build/fuzz_parser

fuzz-run: build/fuzz_parser
	mkdir -p build/corpus
	cp fuzz/corpus/* build/corpus/
	./build/fuzz_parser build/corpus -max_total_time=$(FUZZ_SECONDS) -artifact_prefix=build/

clean:
	rm -rf build demo test_parser *.o crash-* leak-* oom-* timeout-*
