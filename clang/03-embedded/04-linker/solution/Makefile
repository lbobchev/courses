CC      ?= gcc
CFLAGS  := -std=c23 -Wall -Wextra -Wpedantic -g -O2 -ffreestanding \
           -fno-asynchronous-unwind-tables -fno-stack-protector -fno-pie \
           -fno-tree-loop-distribute-patterns -DHOST_SIM
LDFLAGS := -nostdlib -static -no-pie -T link.ld -Wl,-Map=firmware.map \
           -Wl,--build-id=none -Wl,--no-warn-rwx-segments
SRC     := startup.c main.c

ARM_CC     ?= arm-none-eabi-gcc
ARM_CFLAGS := -std=c23 -Wall -Wextra -Wpedantic -g -Os -mcpu=cortex-m3 -mthumb \
              -ffreestanding -fno-asynchronous-unwind-tables -fno-tree-loop-distribute-patterns
ARM_LDFLAGS := -nostdlib -static -T link_arm.ld -Wl,-Map=firmware_arm.map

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

arm: link_arm.ld
	$(ARM_CC) $(ARM_CFLAGS) $(ARM_LDFLAGS) -o firmware_arm.elf $(SRC)

qemu: arm
	qemu-system-arm -M lm3s6965evb -nographic -kernel firmware_arm.elf

clean:
	rm -f firmware.elf firmware.bin firmware.map firmware_arm.elf firmware_arm.map sim build.log

.PHONY: all test sections arm qemu clean
