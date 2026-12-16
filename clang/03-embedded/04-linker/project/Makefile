CC      ?= gcc
CFLAGS  := -std=c23 -Wall -Wextra -Wpedantic -g -O2 -ffreestanding \
           -fno-asynchronous-unwind-tables -fno-stack-protector -fno-pie \
           -fno-tree-loop-distribute-patterns -DHOST_SIM
LDFLAGS := -nostdlib -static -no-pie -T link.ld -Wl,-Map=firmware.map \
           -Wl,--build-id=none -Wl,--no-warn-rwx-segments
SRC     := startup.c main.c


all: firmware.elf

firmware.elf: $(SRC) link.ld
	$(CC) $(CFLAGS) $(LDFLAGS) -o $@ $(SRC)

firmware.bin: firmware.elf
	objcopy -O binary $< $@

sim: tests/sim.c
	$(CC) -std=c23 -Wall -Wextra -Wpedantic -O2 -o $@ $<

test:
	tests/run.sh

sections: firmware.elf
	objdump -h firmware.elf
	nm -n firmware.elf

clean:
	rm -f firmware.elf firmware.bin firmware.map sim build.log

.PHONY: all test sections clean
