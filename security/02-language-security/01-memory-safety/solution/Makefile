CC ?= cc
CFLAGS += -std=c23 -D_POSIX_C_SOURCE=200809L -Wall -Wextra -Wpedantic -Wformat=2 -Wconversion -g
SRC = src/safelib.c
HARDEN = -O2 -U_FORTIFY_SOURCE -D_FORTIFY_SOURCE=3 -fstack-protector-strong \
         -fstack-clash-protection -fcf-protection=full -fno-delete-null-pointer-checks \
         -ftrivial-auto-var-init=zero -fPIE -pie -Wl,-z,relro,-z,now -Wl,-z,noexecstack \
         -Wl,-z,nodlopen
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
