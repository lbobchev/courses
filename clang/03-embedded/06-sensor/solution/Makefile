CC     ?= gcc
CFLAGS := -std=c23 -Wall -Wextra -Wpedantic -g
SRC    := sensor.c fake_bus.c
HDR    := sensor.h fake_bus.h

all: sensor_demo

sensor_demo: $(SRC) main.c $(HDR)
	$(CC) $(CFLAGS) -o $@ $(SRC) main.c

test_sensor: $(SRC) tests/test_sensor.c $(HDR)
	$(CC) $(CFLAGS) -o $@ $(SRC) tests/test_sensor.c

test: test_sensor
	./test_sensor

asan: CFLAGS += -fsanitize=address,undefined
asan: clean test

clean:
	rm -f sensor_demo test_sensor

.PHONY: all test asan clean
