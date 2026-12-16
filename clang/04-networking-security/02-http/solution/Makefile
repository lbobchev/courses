CC      ?= gcc
CFLAGS  := -std=c23 -D_GNU_SOURCE -Wall -Wextra -Wpedantic -g
SERVER  := http_server.c server.c http.c net.c

all: http_server

http_server: $(SERVER) http.h server.h net.h
	$(CC) $(CFLAGS) -o $@ $(SERVER)

test_http: tests/test_http.c http.c http.h
	$(CC) $(CFLAGS) -o $@ tests/test_http.c http.c

rawclient: tests/rawclient.c
	$(CC) $(CFLAGS) -o $@ tests/rawclient.c

test: http_server test_http rawclient
	tests/run.sh

asan: CFLAGS += -fsanitize=address,undefined
asan: clean test

clean:
	rm -f http_server test_http rawclient server.log
	rm -rf .testroot

.PHONY: all test asan clean
