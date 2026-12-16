CC     ?= gcc
CFLAGS := -std=c23 -Wall -Wextra -Wpedantic -g

all: uart_demo

uart_demo: uart.c main.c uart.h
	$(CC) $(CFLAGS) -o $@ uart.c main.c

test_uart: uart.c tests/test_uart.c uart.h
	$(CC) $(CFLAGS) -o $@ uart.c tests/test_uart.c

test: test_uart
	./test_uart

asan: CFLAGS += -fsanitize=address,undefined
asan: clean test

clean:
	rm -f uart_demo test_uart

.PHONY: all test asan clean
