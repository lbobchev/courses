CC     ?= gcc
CFLAGS := -std=c23 -Wall -Wextra -Wpedantic -g
SRC    := evq.c swtimer.c fsm.c kettle.c
HDR    := evq.h swtimer.h fsm.h kettle.h

all: kettle_demo

kettle_demo: $(SRC) main.c $(HDR)
	$(CC) $(CFLAGS) -o $@ $(SRC) main.c

test_fsm: $(SRC) tests/test_fsm.c $(HDR)
	$(CC) $(CFLAGS) -o $@ $(SRC) tests/test_fsm.c

test: test_fsm
	./test_fsm

asan: CFLAGS += -fsanitize=address,undefined
asan: clean test

clean:
	rm -f kettle_demo test_fsm

.PHONY: all test asan clean
