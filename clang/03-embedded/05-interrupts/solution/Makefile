CC     ?= gcc
CFLAGS := -std=c23 -Wall -Wextra -Wpedantic -g
SRC    := irqsim.c app.c
HDR    := irqsim.h app.h

all: irq_demo

irq_demo: $(SRC) main.c $(HDR)
	$(CC) $(CFLAGS) -o $@ $(SRC) main.c

test_irq: $(SRC) tests/test_irq.c $(HDR)
	$(CC) $(CFLAGS) -o $@ $(SRC) tests/test_irq.c

test: test_irq
	./test_irq

asan: CFLAGS += -fsanitize=address,undefined
asan: clean test

clean:
	rm -f irq_demo test_irq

.PHONY: all test asan clean
