CC ?= cc
CFLAGS += -std=c23 -Wall -Wextra -Wpedantic -g
SRC = $(wildcard src/*.c)
OBJ = $(SRC:src/%.c=build/%.o)
LDLIBS = -pthread
TESTFLAGS = -O1 -fsanitize=thread
export TSAN_OPTIONS = halt_on_error=1
.PHONY: all test clean asan

all: $(OBJ)

build:
	mkdir -p build

build/%.o: src/%.c | build
	$(CC) $(CFLAGS) $(OBJFLAGS) -Isrc -c $< -o $@

test: | build
	$(CC) $(CFLAGS) $(TESTFLAGS) -Isrc -Itests tests/test_main.c $(SRC) $(LDLIBS) -o build/test_all
	./build/test_all

asan: | build
	$(CC) $(CFLAGS) -fsanitize=address,undefined -fno-sanitize-recover=all -Isrc -Itests tests/test_main.c $(SRC) $(LDLIBS) -o build/test_asan
	./build/test_asan

clean:
	rm -rf build
