CC ?= cc

.PHONY: all run clean

all: build/c11threads

build:
	mkdir -p build

build/c11threads: c11threads.c | build
	$(CC) -std=c23 -Wall -Wextra -Wpedantic -g c11threads.c -o $@

run: all
	./build/c11threads

clean:
	rm -rf build
