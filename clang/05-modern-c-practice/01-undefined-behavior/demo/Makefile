CC ?= cc

.PHONY: all run asm clean

all: build/o0 build/o2 build/o2_fwrapv build/o2_noalias

build:
	mkdir -p build

build/o0: optimizer.c | build
	$(CC) -std=c23 -O0 -w $< -o $@

build/o2: optimizer.c | build
	$(CC) -std=c23 -O2 -w $< -o $@

build/o2_fwrapv: optimizer.c | build
	$(CC) -std=c23 -O2 -w -fwrapv $< -o $@

build/o2_noalias: optimizer.c | build
	$(CC) -std=c23 -O2 -w -fno-strict-aliasing $< -o $@

run: all
	@for b in o0 o2 o2_fwrapv o2_noalias; do echo "== $$b"; ./build/$$b; done

asm: | build
	$(CC) -std=c23 -O2 -w -S -o - optimizer.c | sed -n '/will_not_overflow:/,/\.size/p'

clean:
	rm -rf build
