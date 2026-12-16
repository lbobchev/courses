CC ?= cc
OUT = legacy-build
CFLAGS = -std=c23 -Wall -Wextra -Wpedantic -g -Iinclude -Isrc -I$(OUT)

all: $(OUT)/tsstat $(OUT)/ts_unit

$(OUT):
	mkdir -p $(OUT)

$(OUT)/ts_version.h: src/ts_version.h.in | $(OUT)
	sed -e 's/@PROJECT_VERSION@/1.2.0/' -e 's/@PROJECT_VERSION_MAJOR@/1/' $< > $@

$(OUT)/tsstat: src/ts.c src/main.c $(OUT)/ts_version.h
	$(CC) $(CFLAGS) src/ts.c src/main.c -o $@

$(OUT)/ts_unit: src/ts.c tests/test_main.c $(OUT)/ts_version.h
	$(CC) $(CFLAGS) -Itests src/ts.c tests/test_main.c -o $@
