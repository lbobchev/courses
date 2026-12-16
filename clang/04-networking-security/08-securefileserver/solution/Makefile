CC      ?= gcc
CFLAGS  := -std=c23 -D_GNU_SOURCE -Wall -Wextra -Wpedantic -g -O2 \
           -fstack-protector-strong -D_FORTIFY_SOURCE=3 -fPIE
LDFLAGS := -pie -Wl,-z,relro,-z,now -Wl,-z,noexecstack
LIB     := pathutil.c

all: secure_server

secure_server: secure_server.c $(LIB) pathutil.h
	$(CC) $(CFLAGS) $(LDFLAGS) -o $@ secure_server.c $(LIB)

test_pathutil: tests/test_pathutil.c $(LIB) pathutil.h
	$(CC) $(CFLAGS) $(LDFLAGS) -o $@ tests/test_pathutil.c $(LIB)

test: all test_pathutil
	tests/run.sh

asan: CFLAGS += -fsanitize=address,undefined
asan: clean test

clean:
	rm -f secure_server test_pathutil server.log

.PHONY: all test asan clean
