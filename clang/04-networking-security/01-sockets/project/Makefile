CC      ?= gcc
CFLAGS  := -std=c23 -D_GNU_SOURCE -Wall -Wextra -Wpedantic -g
LIB     := net.c

all: echo_server echo_client

echo_server: echo_server.c $(LIB) net.h
	$(CC) $(CFLAGS) -o $@ echo_server.c $(LIB)

echo_client: echo_client.c $(LIB) net.h
	$(CC) $(CFLAGS) -o $@ echo_client.c $(LIB)

test_net: tests/test_net.c $(LIB) net.h
	$(CC) $(CFLAGS) -o $@ tests/test_net.c $(LIB)

test: all test_net
	tests/run.sh

asan: CFLAGS += -fsanitize=address,undefined
asan: clean test

clean:
	rm -f echo_server echo_client test_net server4.log server6.log serverd.log

.PHONY: all test asan clean
