CC = gcc
CFLAGS = -std=c23 -Wall -Wextra -Wpedantic -g
SANITIZE = -fsanitize=address,undefined -fno-omit-frame-pointer

.PHONY: all test asan clean

all: minishell

minishell: minishell.c shell.c shell.h
	$(CC) $(CFLAGS) -o $@ minishell.c shell.c

test_shell: tests/test_shell.c shell.c shell.h
	$(CC) $(CFLAGS) -o $@ tests/test_shell.c shell.c

test: test_shell minishell
	./test_shell; unit=$$?; sh tests/run.sh; script=$$?; exit $$((unit | script))

asan: clean
	$(MAKE) test CFLAGS="$(CFLAGS) $(SANITIZE)"

clean:
	rm -f minishell test_shell *.o
