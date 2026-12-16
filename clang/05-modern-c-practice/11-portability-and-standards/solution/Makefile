CC ?= cc
WARN = -Wall -Wextra -Wpedantic
SAN = -fsanitize=address,undefined -fno-sanitize-recover=all
SRC = src/port.c

.PHONY: all test test-c23 test-c17 test-c11 show clean

all: build/portinfo

build:
	mkdir -p build

build/portinfo: src/main.c $(SRC) src/port.h | build
	$(CC) -std=c23 $(WARN) -O2 -Isrc src/main.c $(SRC) -o $@

show: build/portinfo
	./build/portinfo

build/test_%: tests/test_main.c $(SRC) src/port.h tests/check.h | build
	$(CC) -std=$(STD) -DEXPECT_STD='"$(NAME)"' $(WARN) -O1 -g $(SAN) -Isrc -Itests tests/test_main.c $(SRC) -o $@

test-c23: STD = c23
test-c23: NAME = C23
test-c23: build/test_c23
	./build/test_c23

test-c17: STD = c17
test-c17: NAME = C17
test-c17: build/test_c17
	./build/test_c17

test-c11: STD = c11
test-c11: NAME = C11
test-c11: build/test_c11
	./build/test_c11

test: test-c23 test-c17 test-c11

clean:
	rm -rf build
