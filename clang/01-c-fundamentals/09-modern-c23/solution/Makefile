CC = gcc
CFLAGS = -std=c23 -Wall -Wextra -Wpedantic -g
SANITIZE = -fsanitize=address,undefined -fno-omit-frame-pointer

HAVE_MEMSET_EXPLICIT := $(shell printf '\#include <string.h>\nint main(void){char c;memset_explicit(\&c,0,1);}\n' | $(CC) -std=c23 -x c - -o /dev/null >/dev/null 2>&1 && echo 1 || echo 0)
CPPFLAGS = -DHAVE_MEMSET_EXPLICIT=$(HAVE_MEMSET_EXPLICIT)

LIB_SRCS = safeint.c bitutil.c secret.c banner.c
HEADERS = safeint.h bitutil.h secret.h banner.h data/banner.txt

.PHONY: all test asan clean

all: demo

demo: main.c $(LIB_SRCS) $(HEADERS)
	$(CC) $(CFLAGS) $(CPPFLAGS) -o $@ main.c $(LIB_SRCS)

test_c23: tests/test_c23.c $(LIB_SRCS) $(HEADERS)
	$(CC) $(CFLAGS) $(CPPFLAGS) -o $@ tests/test_c23.c $(LIB_SRCS)

test: test_c23
	./test_c23

asan: clean
	$(MAKE) test CFLAGS="$(CFLAGS) $(SANITIZE)"

clean:
	rm -f demo test_c23 *.o
