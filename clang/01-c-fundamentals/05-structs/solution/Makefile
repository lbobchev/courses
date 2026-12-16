CC = gcc
CFLAGS = -std=c23 -Wall -Wextra -Wpedantic -g
SANITIZE = -fsanitize=address,undefined -fno-omit-frame-pointer

.PHONY: all test asan clean

all: demo

demo: main.c packet.c packet.h
	$(CC) $(CFLAGS) -o $@ main.c packet.c

test_packet: tests/test_packet.c packet.c packet.h
	$(CC) $(CFLAGS) -o $@ tests/test_packet.c packet.c

test: test_packet
	./test_packet

asan: clean
	$(MAKE) test CFLAGS="$(CFLAGS) $(SANITIZE)"

clean:
	rm -f demo test_packet *.o
