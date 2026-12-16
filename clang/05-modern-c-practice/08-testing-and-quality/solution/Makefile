CC ?= cc
CFLAGS += -std=c23 -Wall -Wextra -Wpedantic -g
LIB_SRC = src/parse.c src/monitor.c
TEST_SRC = tests/test_main.c $(LIB_SRC) mock/hal_mock.c
INC = -Isrc -Imock -Itests
FUZZ_TIME ?= 5
LLVM_PROFDATA ?= llvm-profdata
LLVM_COV ?= llvm-cov

.PHONY: all test asan coverage coverage-llvm fuzz fuzz-smoke clean

all: build/monitor_app

build:
	mkdir -p build

build/monitor_app: src/main.c src/hal_real.c $(LIB_SRC) | build
	$(CC) $(CFLAGS) -Isrc $^ -o $@

test: | build
	$(CC) $(CFLAGS) -O1 -fsanitize=undefined -fno-sanitize-recover=all $(INC) $(TEST_SRC) -o build/test_all
	./build/test_all

asan: | build
	$(CC) $(CFLAGS) -O1 -fsanitize=address,undefined -fno-sanitize-recover=all $(INC) $(TEST_SRC) -o build/test_asan
	./build/test_asan

coverage: | build
	$(CC) $(CFLAGS) -O0 --coverage $(INC) $(TEST_SRC) -o build/test_cov
	cd build && ./test_cov && gcov -n test_cov-parse.gcno test_cov-monitor.gcno > gcov.txt && cat gcov.txt
	sh tools/check_coverage.sh build/gcov.txt 90

coverage-llvm: | build
	clang $(CFLAGS) -O0 -fprofile-instr-generate -fcoverage-mapping $(INC) $(TEST_SRC) -o build/test_llvmcov
	cd build && LLVM_PROFILE_FILE=cov.%p.profraw ./test_llvmcov > /dev/null && \
	  $(LLVM_PROFDATA) merge -o cov.profdata cov.*.profraw && \
	  $(LLVM_COV) report ./test_llvmcov -instr-profile=cov.profdata ../src/parse.c ../src/monitor.c

fuzz-smoke: | build
	$(CC) $(CFLAGS) -O1 -fsanitize=address,undefined -fno-sanitize-recover=all -Isrc fuzz/fuzz_parse.c fuzz/driver.c src/parse.c -o build/fuzz_smoke
	./build/fuzz_smoke fuzz/corpus/*

fuzz: | build
	clang $(CFLAGS) -O1 -fsanitize=fuzzer,address,undefined -Isrc fuzz/fuzz_parse.c src/parse.c -o build/fuzz_parse
	./build/fuzz_parse -max_total_time=$(FUZZ_TIME) fuzz/corpus

clean:
	rm -rf build
