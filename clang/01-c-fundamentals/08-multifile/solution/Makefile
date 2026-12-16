CC = gcc
CFLAGS = -std=c23 -Wall -Wextra -Wpedantic -g
SANITIZE = -fsanitize=address,undefined -fno-omit-frame-pointer
DEPFLAGS = -MMD -MP
INCLUDES = -Iinclude -Isrc

BUILD = build
SRCS = src/counter.c src/report.c
OBJS = $(SRCS:src/%.c=$(BUILD)/%.o)
DEPS = $(OBJS:.o=.d)
LIB = $(BUILD)/libwc.a

.PHONY: all debug release test asan clean

all: release

debug: CFLAGS += -DDEBUG
debug: wc_tool

release: CFLAGS += -O2 -DNDEBUG
release: wc_tool

wc_tool: src/main.c $(LIB)
	$(CC) $(CFLAGS) $(INCLUDES) -o $@ src/main.c -L$(BUILD) -lwc

$(LIB): $(OBJS)
	ar rcs $@ $^

$(BUILD)/%.o: src/%.c | $(BUILD)
	$(CC) $(CFLAGS) $(INCLUDES) $(DEPFLAGS) -c -o $@ $<

$(BUILD):
	mkdir -p $@

test_wc: tests/test_wc.c $(LIB)
	$(CC) $(CFLAGS) $(INCLUDES) -o $@ tests/test_wc.c -L$(BUILD) -lwc

test:
	sh tests/check_build.sh
	$(MAKE) --no-print-directory test_wc
	./test_wc

asan: clean
	$(MAKE) test CFLAGS="$(CFLAGS) $(SANITIZE)"

clean:
	rm -rf $(BUILD) wc_tool test_wc

-include $(DEPS)
