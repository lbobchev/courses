CC ?= cc
CFLAGS += -std=c23 -D_POSIX_C_SOURCE=200809L -Wall -Wextra -Wpedantic -Wformat=2 -Wconversion -g
SRC = src/safelib.c
# TODO(6): add the hardening flags from the OpenSSF guide (see README section 6).
HARDEN = -O2
SANITIZE = -fsanitize=address,undefined -fno-sanitize-recover=all -fno-omit-frame-pointer

.PHONY: all test check-hardening clean

all: build/memtool_hardened

build:
	mkdir -p build

build/test_all: tests/test_main.c tests/check.h $(SRC) src/safelib.h | build
	$(CC) $(CFLAGS) -O1 $(SANITIZE) -Isrc -Itests tests/test_main.c $(SRC) -o $@

build/memtool_hardened: src/main.c $(SRC) src/safelib.h | build
	$(CC) $(CFLAGS) $(HARDEN) -Isrc src/main.c $(SRC) -o $@

test: build/test_all build/memtool_hardened
	./build/test_all

check-hardening: build/memtool_hardened
	sh tools/check_hardening.sh build/memtool_hardened

clean:
	rm -rf build
