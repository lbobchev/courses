CC ?= cc
CFLAGS += -std=c23 -Wall -Wextra -Wpedantic -ffp-contract=off
SRC = src/perf.c
IS_CLANG := $(shell $(CC) --version 2>/dev/null | grep -c clang)
ifeq ($(IS_CLANG),0)
VECFLAGS = -fopt-info-vec-optimized -fopt-info-vec-missed
else
VECFLAGS = -Rpass=loop-vectorize -Rpass-missed=loop-vectorize
endif

.PHONY: all test bench report clean

all: build/bench

build:
	mkdir -p build

build/test_all: tests/test_main.c $(SRC) src/perf.h tests/check.h | build
	$(CC) $(CFLAGS) -O1 -g -fsanitize=address,undefined -fno-sanitize-recover=all -Isrc -Itests tests/test_main.c $(SRC) -o $@

test: build/test_all
	./build/test_all

build/bench: src/bench.c $(SRC) src/perf.h | build
	$(CC) $(CFLAGS) -O2 -Isrc src/bench.c $(SRC) -o $@

bench: build/bench
	./build/bench

report: | build
	$(CC) $(CFLAGS) -O3 $(VECFLAGS) -Isrc -c src/perf.c -o build/perf_report.o 2>&1 | grep -E 'perf.c' | head -60

clean:
	rm -rf build
