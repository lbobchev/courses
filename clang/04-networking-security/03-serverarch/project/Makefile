CC      ?= gcc
CFLAGS  := -std=c23 -D_GNU_SOURCE -Wall -Wextra -Wpedantic -g
SERVERS := chat_fork chat_select chat_poll chat_epoll

all: $(SERVERS)

chat_%: chat_%.c chat.c chat.h
	$(CC) $(CFLAGS) -o $@ $< chat.c

test_chat: tests/test_chat.c chat.c chat.h
	$(CC) $(CFLAGS) -o $@ tests/test_chat.c chat.c

chatdrv: tests/chatdrv.c
	$(CC) $(CFLAGS) -o $@ tests/chatdrv.c

test: all test_chat chatdrv
	tests/run.sh

asan: CFLAGS += -fsanitize=address,undefined
asan: clean test

clean:
	rm -f $(SERVERS) test_chat chatdrv server.log

.PHONY: all test asan clean
