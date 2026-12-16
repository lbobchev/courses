# Linker Scripts and Startup Code for Freestanding C

> **Level:** Advanced · **Time:** 5-6 hours · **Tested with:** ISO C23 (`-std=c23`), GNU ld 2.44, GCC 14.2 on Linux x86-64. Optional: `arm-none-eabi-gcc` 13 or newer and `qemu-system-arm`.

## What you will build

You build a complete bare-metal program. Bare-metal means that the program runs without an operating system or a C library. The program has three parts. A linker script (`link.ld`) puts code and constants in flash and variables in random-access memory (RAM). A startup function (`_start`) copies the initial values of the variables from flash to RAM. It also clears the zero-initialized variables. A vector table lists the start addresses of the handlers.

You test the program on a normal Linux computer. A script checks the placement of every section with `objdump`, `nm`, and the map file. A small simulator maps a flash image and a RAM block at the addresses of a microcontroller. It runs the real startup code.

## What you will learn

- Describe how a C program becomes an executable and linkable format (ELF) file, with sections and segments.
- Write a GNU ld script with `MEMORY`, `SECTIONS`, `AT>`, `NOLOAD`, `KEEP`, and `/DISCARD/`.
- Explain the difference between the load address (LMA) and the run address (VMA).
- Write the startup code that initializes `.data` and `.bss`.
- Build a vector table and explain why its first entry is the stack pointer.
- Check a link result with `objdump -h`, `nm`, `readelf`, and the map file.

## Before you start

### Prerequisites

- You can compile and link a C program from the command line.
- You know what a global variable, a `static` variable, and a `const` global are.
- You can use a pointer to read and write 32-bit words.
- You know the difference between flash (non-volatile) and RAM (volatile) memory.

### Setup

1. Install `gcc` 14 or newer, GNU binutils (`ld`, `objdump`, `nm`, `objcopy`, `readelf`), `make`, and a POSIX shell (a shell that follows the Portable Operating System Interface standard).
2. Use Linux on x86-64 for the simulated reset. On another system, the script prints SKIP for that one check.
3. Open a terminal in the module folder and run these commands:

```
cd project
make test       # builds firmware.elf and runs tests/run.sh; fails until the tasks are done
make sections   # shows objdump -h and nm -n for the build
make clean
```

The finished code is in `solution/`. It also has an optional ARM target (`make arm`, `make qemu`). That target needs `arm-none-eabi-gcc` and `qemu-system-arm`.

## 1. From C source to an executable

Each section ends with a Source line. "Checked" means that the fact was read in that source or run on this computer (GCC 14.2, GNU ld 2.44).

1. The compiler turns each `.c` file into an object file (`.o`). An object file has sections (`.text`, `.data`, `.bss`, `.rodata`) and a symbol table. A call to a function in another file is a "relocation". The linker fills in each relocation.
2. The linker joins the sections of all object files into output sections. It gives each output section an address and resolves the symbols.
3. A linker script (`-T link.ld`) controls this. Without `-T`, ld uses a built-in default script for the host operating system. That script places the program at an address that the operating system loader accepts. It also adds sections for the C library start-up.
4. The output format is ELF (Executable and Linkable Format). An ELF file has a section header table (for tools) and a program header table (segments, for loaders).
5. A section is a named piece of the program, such as code or read-only data. A segment (`PT_LOAD`) is a range of the file that a loader maps into memory.
6. Use these tools: `objdump -h file.elf` (sections with VMA and LMA), `nm -n file.elf` (symbols by address), `readelf -lW file.elf` (segments), `size file.elf` (sizes), `objcopy -O binary file.elf file.bin` (raw image: what you write to flash).

Source: https://sourceware.org/binutils/docs/ld/Scripts.html (checked: linker scripts and the list of commands). The tools were run on the module build; the outputs are in sections 3 and 8.

## 2. Sections and where C objects go

| C object | Section | Memory at run time | Stored in the file |
|---|---|---|---|
| function | `.text` | flash | yes |
| `const int x = 100;` at file scope | `.rodata` | flash | yes |
| string literal | `.rodata` | flash | yes |
| `int x = 42;` at file scope | `.data` | RAM | yes (the initial value) |
| `int x;` or `int x = 0;` at file scope | `.bss` | RAM | no (only the size) |
| `static` local with initial value | `.data` or `.bss` | RAM | as above |
| local variable | stack | RAM | no |

1. With `-fno-common` (the default since GCC 10), an uninitialized global goes to `.bss`. Older compilers used "common" symbols. The linker script keeps `*(COMMON)` for old objects.
2. With `-ffunction-sections -fdata-sections`, each function and each variable gets its own section (`.text.name`, `.data.name`). The script must therefore match `*(.text .text.*)`. Then `-Wl,--gc-sections` can remove unused code. Add `KEEP(...)` for sections that nobody references but that must stay (the vector table).
3. `nm` letters: `T` code, `R` or `r` read-only data, `D` or `d` initialized data, `B` or `b` zero-initialized data, `A` absolute address. A capital letter means a global symbol. A lower-case letter means a local (`static`) symbol.
4. Read-only data in flash saves RAM. Put tables and strings in `const` objects.

Source: nm letters and sections were checked on this build (`nm -n` output in section 8). `-fno-common` default since GCC 10: https://gcc.gnu.org/gcc-10/porting_to.html (NOT fetched).

## 3. The GNU ld script language

1. `ENTRY(symbol)` sets the entry point (the address in the ELF header). Here it is `_start`. The simulator and the real chip use the vector table instead. The ELF entry is useful for debuggers and for hosted loaders.
2. `MEMORY { name (attributes) : ORIGIN = address, LENGTH = size }` defines the regions. Attributes: `r`, `w`, `x`, `a`, `i`, `l`, `!`. Here: `flash (rx)` and `ram (rwx)`.
3. `SECTIONS { ... }` defines output sections and what goes into them. An input description such as `*(.text .text.*)` means "this section from all input files".
4. The location counter `.` is the current address (a VMA). You can assign it (`. = ALIGN(4);`) and use it in symbol definitions: `_sdata = .;`.
5. `> region` puts a section in a memory region (the VMA). `AT > region` sets the load address (LMA) to the next free address in that region.
6. `LOADADDR(.data)` returns the LMA of an output section. `_sidata = LOADADDR(.data);` gives startup code the address of the initial values. A script that sets `_sidata = .;` before `.data` (an older style) is correct only when the LMA follows directly.
7. `(NOLOAD)` after a section name marks the section as not loaded from the file. `.bss` does not take space in the flash image.
8. `KEEP(*(.vectors))` stops the linker from removing the section when you use `--gc-sections`.
9. `/DISCARD/ : { ... }` drops input sections from the output. Use it for `.eh_frame*` (exception unwind tables, which `-fno-asynchronous-unwind-tables` mostly removes already), `.comment` (compiler version string), and `.note*`.
10. `PROVIDE(symbol = expr);` defines a symbol only when the program does not define it (a default). `ASSERT(expr, "message");` stops the link with a message when `expr` is zero. Use `ASSERT` to catch overflow: for example `ASSERT(_ebss <= ORIGIN(ram) + LENGTH(ram), "RAM overflow")`. The linker already reports "region `ram' overflowed" when a section does not fit in its region.
11. A symbol in a linker script is an address, not a variable. In C you declare `extern uint32_t _sdata;` and you use `&_sdata`. Never read the value of `_sdata`: there is no object at that address in your sense.
12. Alignment: align the end of `.data` and `.bss` to 4 bytes with `. = ALIGN(4);`. The startup code copies 32-bit words.

```
MEMORY
{
    flash (rx)  : ORIGIN = 0x08000000, LENGTH = 1M
    ram   (rwx) : ORIGIN = 0x20000000, LENGTH = 128K
}

SECTIONS
{
    .data : {
        _sdata = .;
        *(.data .data.*)
        . = ALIGN(4);
        _edata = .;
    } > ram AT > flash

    _sidata = LOADADDR(.data);
}
```

Source: https://sourceware.org/binutils/docs/ld/Output-Section-LMA.html (checked: `AT(expr)`, `AT>region`, load address versus run address, the ROM-to-RAM copy example). https://sourceware.org/binutils/docs/ld/Output-Section-Type.html (checked: `NOLOAD`). https://sourceware.org/binutils/docs/ld/Output-Section-Discarding.html (checked: `/DISCARD/`; the page does not mention `KEEP` or `.eh_frame`). `ENTRY`, `PROVIDE`, `ASSERT`, `KEEP`, `LOADADDR`, `ALIGN` semantics: NOT checked on a web page; `ENTRY`, `KEEP`, `LOADADDR`, `NOLOAD`, `AT >`, `/DISCARD/`, `ALIGN` were run in this module (25 checks pass).

## 4. LMA and VMA: the key idea

1. The virtual memory address (VMA) is the address where the code expects the object at run time. The load memory address (LMA) is the address where the bytes are stored in the image.
2. For `.text` and `.rodata` they are the same. For `.data` they differ: the VMA is in RAM (`0x20000000`), and the LMA is in flash (right after `.rodata`).
3. A flash programmer or a loader writes the bytes of each section to its LMA. The program cannot find them at the VMA after power-up, because RAM is empty. The startup code copies the bytes from the LMA to the VMA.
4. `.bss` has a VMA in RAM and no content. The startup code writes zeros.
5. `objdump -h` shows both addresses. For this module:

```
Idx Name          Size      VMA               LMA
  0 .vectors      00000010  0000000008000000  0000000008000000
  1 .text         0000015e  0000000008000020  0000000008000020
  2 .rodata       00000004  0000000008000180  0000000008000180
  3 .data         00000014  0000000020000000  0000000008000184
  4 .bss          00000104  0000000020000020  0000000008000198
```

(Printed by the solution on 2026-12-14. The `.bss` row shows an LMA, but the section has no `CONTENTS` flag, so nothing is stored for it.)

6. `objcopy -O binary firmware.elf firmware.bin` writes the image in LMA order. Its size is the end of the `.data` LMA minus the flash base. The `.bss` bytes are not in it.

Source: https://sourceware.org/binutils/docs/ld/Output-Section-LMA.html (checked: LMA and VMA definitions). The section table was produced by `objdump -h` on the solution build.

## 5. Startup code

1. After reset, an ARM Cortex-M central processing unit (CPU) reads two 32-bit words from address 0 (or from the vector table base). The first word is the initial stack pointer (SP). The second word is the address of the reset handler. The CPU sets SP and jumps to the handler. No C code has run, so global variables are not valid yet.
2. The reset handler must do these steps, in this order, before it calls any code that uses globals:
   1. Set up clocks and the watchdog if the chip needs it (chip specific, not in this module).
   2. Copy `.data` from its LMA to its VMA.
   3. Fill `.bss` with zeros.
   4. Call static constructors. C does not need this step. A C23 `constexpr` object has no run-time initialization. GCC `constructor` attribute functions are in `.init_array`.
   5. Call `main` (or `app_main`).
3. The C standard says that objects with static storage duration are zero-initialized or set to their initializer before the program starts. In a hosted system, the operating system loader and the C library do this. In a freestanding system, your code does it.
4. The copy loops use 32-bit words. The start and the end addresses must therefore be 4-byte aligned (`ALIGN(4)` in the script).
5. Compile the startup code so that it does not depend on initialized data. A loop that zeroes `.bss` must not read a global that lives in `.bss`.
6. GCC can turn a copy loop into a call to `memcpy`, and a zero loop into a call to `memset` (at `-O2` with `-ftree-loop-distribute-patterns`). In a program with `-nostdlib`, this gives "undefined reference to `memset`". Use `-fno-tree-loop-distribute-patterns`, or provide your own `memcpy` and `memset`. GCC states that even a freestanding program must provide `memcpy`, `memmove`, `memset`, and `memcmp`.
7. The entry function never returns. Mark it `[[noreturn]]`. If `app_main` returns by mistake, the CPU runs random code. End the function with `for (;;) { }`.

```c
[[noreturn, gnu::used]] void _start(void)
{
    const uint32_t *src = &_sidata;
    for (uint32_t *dst = &_sdata; dst < &_edata;)
        *dst++ = *src++;
    for (uint32_t *dst = &_sbss; dst < &_ebss;)
        *dst++ = 0;
    app_main();
}
```

Source: https://sourceware.org/binutils/docs/ld/Output-Section-LMA.html (checked: the page's example copies initialized data from ROM to RAM and zeroes `.bss` in startup code). https://gcc.gnu.org/onlinedocs/gcc/Standards.html (checked: a freestanding program must provide `memcpy`, `memmove`, `memset`, `memcmp`; GCC may call them). The undefined-reference problem at `-O2` was not reproduced here. The build flag `-fno-tree-loop-distribute-patterns` is in the Makefile as a precaution.

## 6. The vector table

1. The vector table is an array of addresses at a fixed place (address 0 on lm3s6965, or the vector table offset register (`VTOR`) on other Cortex-M chips). Entry 0 is the initial stack pointer value. Entry 1 is the reset handler. The next entries are exception handlers (non-maskable interrupt (NMI), HardFault, and so on), then the interrupt handlers of the chip.
2. The stack grows down, so the initial stack pointer is the end of RAM: `_estack = ORIGIN(ram) + LENGTH(ram);`.
3. On Cortex-M, the address of a handler has bit 0 set (the Thumb bit). GCC sets this bit when you convert a function pointer of a Thumb function to an integer. A hand-written table in an assembler file must add it (`_start | 1`).
4. In C, put the table in its own section: `[[gnu::section(".vectors"), gnu::used]] const uintptr_t vectors[2] = { (uintptr_t)&_estack, (uintptr_t)_start };`. Use `const` so that the table goes to flash. The pointer-to-integer conversion keeps `-Wpedantic` quiet. It works because `uintptr_t` is as wide as a pointer.
5. The linker script puts `.vectors` first in flash with `KEEP(*(.vectors))`.
6. Two checks of the test make sure that the first word of the flash image is `_estack`, and that the second word is `_start`.
7. On the host, the entries are 8 bytes wide (64-bit pointers). The test script reads the word size from `readelf -h`.

Source: the ARM Cortex-M reset behavior is described in the ARM Architecture Reference Manual (NOT fetched; paywalled login). QEMU (a machine emulator) board facts: https://www.qemu.org/docs/master/system/arm/stellaris.html (checked: lm3s6965evb has a Cortex-M3, 256 KiB flash and 64 KiB SRAM). `[[gnu::section]]` and `[[gnu::used]]` compile with GCC 14.2 and `-std=c23 -Wpedantic`.

## 7. Freestanding C

1. A freestanding implementation has no operating system. Program startup is implementation-defined. The name and type of the function that starts the program are implementation-defined, so `main` is not required. This is why the example calls the function `app_main` and the entry is `_start`.
2. GCC's `-ffreestanding` defines `__STDC_HOSTED__` as 0. It does not assume that library function names (`printf`, `memcpy`) have their standard meaning.
3. A freestanding C23 program may use these headers: `<float.h>`, `<iso646.h>`, `<limits.h>`, `<stdalign.h>`, `<stdarg.h>`, `<stdbool.h>`, `<stddef.h>`, `<stdint.h>`, `<stdnoreturn.h>`, and the C23 `<stdbit.h>`. Parts of `<stdlib.h>`, `<string.h>`, `<math.h>`, and `<fenv.h>` are available only under conditions.
4. `-nostdlib` tells the linker to leave out the C library and the standard start files (`crt0`/`crt1`). You must supply `_start`, `memcpy`, and so on.
5. Do not call `printf`, `malloc`, or `exit` in freestanding code. Output goes to a universal asynchronous receiver/transmitter (UART) register or to a semihosting call.
6. On the host build, `app_main` ends the process with the Linux `exit_group` system call (number 231 on x86-64). It is written as inline assembler. This is only for the simulator and is guarded by `HOST_SIM`.

Source: https://en.cppreference.com/w/c/language/conformance (checked: C23 freestanding header list including `<stdbit.h>`; the page does not mention `<stdckdint.h>` and does not discuss startup). The `main`-not-required rule is from the C standard section 5.1.2.1 (NOT fetched). https://gcc.gnu.org/onlinedocs/gcc/Standards.html (checked: `-ffreestanding` sets `__STDC_HOSTED__` to 0).

## 8. Host build and simulated reset

The same code and the same linker script build on the host with GCC. The result is an ELF file that Linux cannot run directly. The reason is that the loader maps `.data` by its VMA and does not copy from the LMA. The module therefore tests in two ways.

1. Static checks (`tests/run.sh`): section VMA and LMA with `objdump -h`, symbol values with `nm`, program headers with `readelf`, the first words of the raw image with `od`, and the memory regions in the map file.
2. Simulated reset (`tests/sim.c`): the program maps 1 MiB (mebibyte) at `0x08000000` and 128 KiB (kibibyte) at `0x20000000` with `mmap` (`MAP_FIXED_NOREPLACE`). It loads `firmware.bin` into the flash area and fills RAM with `0xAA`. It reads the reset vector and calls it. The firmware's own startup code then copies `.data` and clears `.bss`. `app_main` checks the globals and exits with a bit mask (1 = `.data` wrong, 2 = `.bss` wrong, 4 = `.rodata` wrong).
3. The RAM fill proves that the startup code works. Without the `.bss` loop, the test fails with exit code 2 (checked by removing the loop on 2026-12-14).
4. Build flags for the host: `-ffreestanding -nostdlib -static -no-pie -fno-pie -fno-asynchronous-unwind-tables -fno-stack-protector -fno-tree-loop-distribute-patterns -T link.ld -Wl,-Map=firmware.map -Wl,--build-id=none -Wl,--no-warn-rwx-segments`.
5. The map file lists the memory regions and the placement of each input section. Read "Memory Configuration" first, then the sections.

```
Memory Configuration

Name             Origin             Length             Attributes
flash            0x0000000008000000 0x0000000000100000 xr
ram              0x0000000020000000 0x0000000000020000 xrw
```

6. `nm -n` from the solution:

```
0000000008000000 R vectors
0000000008000020 T _start
0000000008000180 R g_const
0000000008000184 A _sidata
0000000020000000 D g_array
0000000020000000 D _sdata
0000000020000010 D g_init
0000000020000014 D _edata
0000000020000020 B g_bss_array
0000000020000020 B _sbss
0000000020000120 B g_zero
0000000020000124 B _ebss
0000000020020000 R _estack
```

`g_const` is in flash (`R`). `g_init` is in RAM with an initial value (`D`). `g_zero` and `g_bss_array` are in RAM with no stored value (`B`).

Source: output of `objdump -h`, `nm -n`, and the map file from GNU ld 2.44 on 2026-12-14. `MAP_FIXED_NOREPLACE` is documented in `man 2 mmap` (NOT fetched).

## 9. The ARM Cortex-M target (optional)

1. Use `arm-none-eabi-gcc -mcpu=cortex-m3 -mthumb -ffreestanding -nostdlib -T link_arm.ld`.
2. The QEMU board `lm3s6965evb` (Cortex-M3, 256 KiB flash at address 0, 64 KiB static random-access memory (SRAM) at `0x20000000`) loads an ELF file with `-kernel`. `link_arm.ld` has flash at 0 and 64 KiB RAM.
3. The UART0 of that board has its data register at `0x4000C000`. On ARM, `app_main` writes `OK` or `FAIL` to it. Run: `qemu-system-arm -M lm3s6965evb -nographic -kernel firmware_arm.elf`. The expected output is `OK`.
4. This part is NOT RUN in the verification of this module: the toolchain and QEMU are not installed on the test machine.
5. Typical extra needs on a real chip: clock setup, a full vector table with fault handlers, and a `.heap` or `.stack` region with `ASSERT` checks.

Source: https://www.qemu.org/docs/master/system/arm/stellaris.html (checked: board CPU and memory sizes). The UART address `0x4000C000` is from the Stellaris LM3S6965 data sheet (NOT fetched).

## 10. Pitfalls and checks

1. Missing `KEEP`: with `--gc-sections`, the vector table disappears.
2. Wrong `_sidata`: set it with `LOADADDR(.data)`.
3. `.bss` without `NOLOAD`: the flash image grows by the size of `.bss`.
4. `_edata` or `_ebss` not aligned: the word loop writes past the end.
5. Declaring `extern uint32_t _sdata[];` is also correct. Declaring `extern uint32_t _sdata = 0;` is wrong.
6. A global with an initializer is used before the copy runs (for example, in a constructor): it has the wrong value.
7. A function in `.data`, or a table in `.bss`, that code reads before startup completes.
8. Stack overflow: the stack grows down toward `.bss`. Place the stack at the end of RAM, and add a guard region or a watermark.
9. Check the result every time with `objdump -h` and the map file. A wrong link rarely gives an error. It gives a program that fails at run time.

Source: practice. The `NOLOAD` and `KEEP` behavior was checked as described in sections 3 and 8.

## Coming from another language

- Java, Python, JavaScript: a runtime loads your program and initializes the globals. In bare-metal C, you write that runtime yourself. It is the startup code, around 15 lines.

## Project tasks

1. **Flash sections.** Goal: in `link.ld`, place `.vectors` (with `KEEP`), `.text`, and `.rodata` in `flash`. Hint: use `> flash`. Tests: `.vectors` is at `0x08000000`, and the three sections are in flash.
2. **The `.data` section.** Goal: place `.data` in `ram` with its load address in `flash`. Define `_sdata`, `_edata` (aligned to 4), and `_sidata = LOADADDR(.data)`. Remove the placeholder lines for these symbols. Tests: VMA in RAM, LMA in flash, and the symbols match the section.
3. **The `.bss` section.** Goal: place `.bss (NOLOAD)` in `ram` after `.data`, with `_sbss` and `_ebss` (aligned to 4). Remove the placeholders. Tests: VMA in RAM, no file contents, and the symbols match.
4. **Discard.** Goal: add `/DISCARD/ : { *(.eh_frame*) *(.comment) *(.note*) }`. Tests: `objdump -h` shows no `.eh_frame` and no `.comment`.
5. **Copy `.data`.** Goal: in `_start`, copy words from `_sidata` to `_sdata .. _edata`. Tests: the simulated reset finds `g_init == 42` and `g_array` correct (RAM starts with `0xAA` bytes).
6. **Clear `.bss`.** Goal: write zero to every word from `_sbss` to `_ebss`. Tests: the simulated reset finds `g_zero` and `g_bss_array` equal to 0.
7. **Vector table.** Goal: fill `vectors[0]` with `(uintptr_t)&_estack` and `vectors[1]` with `(uintptr_t)_start`. Tests: the first two words of the flash image match `_estack` and `_start`, and the simulator can start from them.

## Run the tests

```
cd solution && make test
```

Expected result for `solution/`: `25 passed, 0 failed`. On a computer that is not Linux x86-64, the simulated reset is skipped and the result is `24 passed, 0 failed`. The unchanged starter in `project/` gives `14 passed, 11 failed`.

## Common mistakes

- Use `_sdata` as a value (`_sdata == 0`) and not as an address (`&_sdata`).
- Forget `AT > flash`. Then the image has no initial values for the variables.
- Put `.bss` before `.data` and set `_sbss` and `_edata` in a wrong order.
- Use a hosted `main` with `-nostdlib`. There is no `crt0` that calls it.
- Let GCC emit `memset` and `memcpy` for the startup loops, and do not provide them.
- Forget `KEEP` on the vector table.

## Going further

- Add a `.stack` section of 4 KiB at the end of RAM, and an `ASSERT` that RAM is not full.
- Add `-ffunction-sections -fdata-sections -Wl,--gc-sections` and show the smaller `.text`.
- Add a second `.data`-like region in a section named `.fastcode` that runs from RAM but is stored in flash.
- Install `arm-none-eabi-gcc` and QEMU, run `make qemu`, and write down the result.

## Verification status

Run on 2026-12-14 with GCC 14.2.0, GNU ld 2.44, Debian, x86-64:
- `solution/`: `make test` gave `25 passed, 0 failed` (this includes the simulated reset). A mutation test (removing the `.bss` zero loop) gave `24 passed, 1 failed` with simulator exit code 2.
- `project/`: `make` links. `make test` gave `14 passed, 11 failed`, exit code 2.
- `make sections` and the map file were read and quoted above.
- `make arm` and `make qemu`: NOT RUN: need `arm-none-eabi-gcc` and `qemu-system-arm`.
- clang 19 with `ld.lld`: NOT RUN.

## Sources

- https://sourceware.org/binutils/docs/ld/Scripts.html : list of linker script commands (checked). Used in section 1.
- https://sourceware.org/binutils/docs/ld/Output-Section-LMA.html : `AT`, `AT>`, LMA and VMA definitions, ROM-to-RAM example (checked). Used in sections 3, 4, and 5.
- https://sourceware.org/binutils/docs/ld/Output-Section-Type.html : `NOLOAD` (checked). Used in section 3.
- https://sourceware.org/binutils/docs/ld/Output-Section-Discarding.html : `/DISCARD/` (checked). Used in section 3.
- https://en.cppreference.com/w/c/language/conformance : freestanding headers in C23 (checked). Used in section 7.
- https://gcc.gnu.org/onlinedocs/gcc/Standards.html : freestanding GCC, `memcpy` and `memset`, `__STDC_HOSTED__` (checked). Used in sections 5 and 7.
- https://www.qemu.org/docs/master/system/arm/stellaris.html : QEMU board facts (checked). Used in sections 6 and 9.
- https://gcc.gnu.org/gcc-10/porting_to.html : `-fno-common` default since GCC 10 (NOT fetched). Used in section 2.
- Not fetched, no URL: ARM Architecture Reference Manual (ARM Cortex-M reset behavior), C standard section 5.1.2.1 (`main` not required), `man 2 mmap` (`MAP_FIXED_NOREPLACE`), Stellaris LM3S6965 data sheet (UART address `0x4000C000`).
- Not checked against a source: ARM reset sequence, the Thumb bit, the LM3S6965 UART address, `-fno-common` default, `MAP_FIXED_NOREPLACE`.

Content without a source is the author's own design.
