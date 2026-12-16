CC ?= cc
CFLAGS += -std=c23 -Wall -Wextra -Wpedantic -g
SRC = src/request.c src/secure.c
HAVE_ME := $(shell printf '\#include <string.h>\nint main(void){char b[1];memset_explicit(b,0,1);return 0;}' | $(CC) -std=c23 -Werror=implicit-function-declaration -x c - -o /dev/null 2>/dev/null && echo -DHAVE_MEMSET_EXPLICIT)
DEFS = $(HAVE_ME)
HARDEN = -O2 -D_FORTIFY_SOURCE=3 -fstack-protector-strong -fstack-clash-protection -fcf-protection=full \
         -fPIE -pie -Wl,-z,relro,-z,now -Wl,-z,noexecstack

.PHONY: all test asan hardened check-hardening clean

all: build/reqtool

build:
	mkdir -p build

build/reqtool: src/main.c $(SRC) | build
	$(CC) $(CFLAGS) $(DEFS) -O2 -Isrc $^ -o $@

test: | build
	$(CC) $(CFLAGS) $(DEFS) -O1 -fsanitize=address,undefined -fno-sanitize-recover=all -Isrc -Itests tests/test_main.c $(SRC) -o build/test_all
	./build/test_all

asan: test

hardened: | build
	$(CC) $(CFLAGS) $(DEFS) $(HARDEN) -Isrc src/main.c $(SRC) -o build/reqtool_hardened

check-hardening: hardened
	sh tools/check_hardening.sh build/reqtool_hardened

clean:
	rm -rf build
