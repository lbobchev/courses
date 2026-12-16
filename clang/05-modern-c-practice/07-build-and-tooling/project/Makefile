BUILD_DIR ?= build
CC ?= cc
CMAKE ?= cmake
CTEST ?= ctest

.PHONY: all test asan clean legacy format-check

all:
	$(CMAKE) -S . -B $(BUILD_DIR) -DCMAKE_C_COMPILER=$(CC)
	$(CMAKE) --build $(BUILD_DIR)

test: all
	$(CTEST) --test-dir $(BUILD_DIR) --output-on-failure --no-tests=error

asan:
	$(CMAKE) -S . -B build-asan -DTEXTSTAT_SANITIZE=ON -DCMAKE_C_COMPILER=$(CC)
	$(CMAKE) --build build-asan
	$(CTEST) --test-dir build-asan --output-on-failure --no-tests=error

legacy:
	$(MAKE) -f legacy.mk

format-check:
	clang-format --dry-run --Werror src/*.c include/textstat/*.h tests/test_main.c

clean:
	rm -rf build build-asan build-clang legacy-build
