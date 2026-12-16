# volatile and Memory-Mapped I/O in C23

> **Level:** Intermediate · **Time:** 3-4 hours · **Tested with:** International Organization for Standardization (ISO) C23 (`-std=c23`), GNU Compiler Collection (GCC) 14.2

## What you will build

You write a small driver for a simulated serial port (UART). The UART has three registers: data, status, and control. The driver sets the baud divisor. It sends and receives bytes by polling the status register. It changes single fields in a register and keeps the other bits unchanged. The tests run on a normal computer. They use a `struct` in ordinary memory in place of the hardware.

## What you will learn

- Explain what `volatile` guarantees and what it does not guarantee.
- Describe a device with a `struct` that overlays its registers.
- Poll a status flag with a time limit.
- Change one field of a register with a read-modify-write (RMW) helper.
- Explain why the compiler removes some accesses without `volatile`.
- Test hardware code on a host with a fake register block.

## Before you start

**Prerequisites**

- You can use the bitwise operators `&`, `|`, `~`, `<<`, `>>` on unsigned integers.
- You can define a `struct` and use a pointer to it.
- You know that an optimizing compiler can remove or merge memory reads and writes.

**Setup**

1. Install `gcc` 14 or newer (or `clang` 19 or newer) and `make`.
2. Run these commands:

   ```
   cd project
   make test      # builds and runs the tests; they fail until you finish the tasks
   make           # builds the demo ./uart_demo
   make asan
   make clean
   ```

3. The finished code is in `solution/`. Use the same commands there.

## 1. Memory-mapped I/O (MMIO)

Each section ends with a Source line. "Checked" means the fact was read in that source or run with GCC 14.2.

1. A peripheral is a device, such as a UART, a timer, or a general-purpose input and output (GPIO) block. It shows its registers at fixed addresses in the central processing unit (CPU) address space. A load or a store to such an address talks to the device, not to random access memory (RAM).
2. A register access can have a side effect. Reading the data register can remove a byte from the receive buffer. The receive buffer works as a first-in, first-out (FIFO) queue. Writing the data register can start a transmission. Reading a status register can clear a flag.
3. A register is not a memory cell. It can change without a store by your code (a flag goes high). Two writes in a row can both matter.
4. Register width matters. A 32-bit register must be accessed with a 32-bit load or store on most chips. An 8-bit access to a 32-bit register can fault or give the wrong result. Use `uint32_t` members.
5. Example register map used in this module:

| Offset | Name | Meaning |
|---|---|---|
| 0x00 | DR | data (write: transmit, read: receive) |
| 0x04 | SR | status: bit 5 TX_READY, bit 6 RX_READY |
| 0x08 | CR | control: bit 0 TX_ENABLE, bit 1 RX_ENABLE, bits 8 to 15 baud divisor |

Source: https://en.cppreference.com/w/c/language/volatile (checked: memory-mapped I/O is one intended use of `volatile`). Register maps come from the vendor reference manual of each chip. This one is invented for this module.

## 2. What `volatile` means

1. Every read or write through a `volatile`-qualified lvalue (an expression that names an object) is an observable side effect. The compiler must do the access in the order of the program text. It may not remove it, merge it, or invent it.
2. Without `volatile`, the compiler assumes that only your code changes the memory. It can keep a value in a CPU register, remove a store that a later store overwrites, and turn a polling loop into an endless loop.
3. The assembler output of GCC 14.2 at `-O2` shows the effect. In the non-volatile version, the loop reads the status register one time and then spins on the same CPU register value forever. In the `volatile` version the loop reads memory on each turn. In the second pair, `twice` keeps two stores and `twice_plain` keeps only the last one.

```c
uint32_t wait_plain(uint32_t *sr)           { while (!(*sr & 0x20)) { } return 1; }
uint32_t wait_vol(volatile uint32_t *sr)    { while (!(*sr & 0x20)) { } return 1; }
void twice(volatile uint32_t *dr)           { *dr = 1; *dr = 2; }
void twice_plain(uint32_t *dr)              { *dr = 1; *dr = 2; }
```

Generated code (x86-64, `-O2`): `wait_plain` has `testb $32,(%rdi)` before the loop and then a jump to itself. `wait_vol` has `movl (%rdi),%eax` inside the loop. `twice` has two `movl` stores. `twice_plain` has one.

4. Even an unused read counts. `(void)*reg;` reads a `volatile` register. Use it to clear a flag by reading.
5. Accessing a `volatile` object through a non-volatile pointer is undefined behavior. Do not cast the `volatile` away.
6. `volatile` is a qualifier, like `const`. It can be on a member, on a struct, or on a pointer target.

Source: https://en.cppreference.com/w/c/language/volatile (checked: observable side effect, ordering within one thread, undefined behavior for a non-volatile access, no removal). Generated code: run with GCC 14.2 (`gcc -O2 -S`).

## 3. What `volatile` does not do

1. No atomicity. A 32-bit access that the CPU does in two steps can be torn. A read-modify-write of a bit is three steps.
2. No ordering between threads or between cores, and no memory barrier. Two threads that share a `volatile` variable still have a data race, which is undefined behavior. Use `_Atomic` or `<stdatomic.h>` for shared data between threads.
3. No ordering between a `volatile` access and a normal access. GCC states that accesses to non-volatile objects are not ordered relative to volatile ones. To order a normal store before a register store, use a compiler barrier: `asm volatile ("" : : : "memory");`. It stops the compiler only.
4. No ordering at the CPU or bus level. On ARM Cortex-M and on larger cores, a write to a device can wait in a write buffer. Use the barrier instructions of the architecture (`dmb`, `dsb`, `isb` on ARM). Do this when a vendor manual says so. For example, do it after you enable a clock and before you use the peripheral.
5. `volatile` does not make `x++` atomic. For a variable that an interrupt handler and the main loop share, `volatile` is needed but is not enough when the update has more than one step. The usual fix is to disable the interrupt for the update, or to use an atomic type. Section 9 gives the rule.
6. `volatile` is not a fix for a wrong program. Do not add it to hide a race that you do not understand.

Source: https://en.cppreference.com/w/c/language/volatile (checked: no atomicity, no synchronization, no memory ordering; data race is undefined behavior). https://gcc.gnu.org/onlinedocs/gcc/Volatiles.html (checked: non-volatile accesses are not ordered with volatile ones, `asm volatile ("" : : : "memory")` as compiler barrier, avoid volatile bit-fields for hardware). The ARM barrier instruction names are NOT checked against the ARM manual.

## 4. The struct overlay

1. Describe the registers with a `struct` and put `volatile` on every member. A pointer to such a struct then gives volatile accesses.
2. The order of the members is the order of the offsets. Use `static_assert` on `sizeof` and `offsetof` so that padding or a wrong order cannot compile.
3. For a real device, a pointer to a fixed address comes from an integer: `((uart_regs *)0x40001000u)`. This is implementation-defined. It is, however, the method that compiler vendors document for embedded targets. Wrap it in one macro or one `static inline` function, so that the address appears once.
4. The driver functions take a `uart_regs *` as a parameter. They do not use a global base address. This gives two benefits. You can drive two UARTs with the same code. You can pass a fake register block in a test.

```c
typedef struct {
    volatile uint32_t dr;
    volatile uint32_t sr;
    volatile uint32_t cr;
} uart_regs;

static_assert(sizeof(uart_regs) == 12);
static_assert(offsetof(uart_regs, sr) == 0x04);

#define UART0 ((uart_regs *)0x40001000u)
```

5. A register that the software must only read is `const volatile`: `const volatile uint32_t sr;`. A write is then a compile error. A register that is only written can be plain `volatile`.
6. Add `volatile` to members. Do not rely on `typedef volatile struct { ... } name;` for new code. The whole-struct form also works. A member-level qualifier shows the intent per register. It also allows `const volatile` for status registers.
7. A struct with gaps (reserved registers) needs padding members, such as `uint32_t reserved0[3];`. Check the next offset with `static_assert(offsetof(...) == ...)`.
8. Struct overlay breaks when the compiler adds padding, when the register block has registers of different widths, or when the CPU needs word access. `static_assert` finds the first problem.

Source: https://en.cppreference.com/w/c/language/volatile (checked: struct members inherit the qualification of the struct, `const volatile` form). `offsetof` and `static_assert` are standard C (compile-checked with GCC 14.2).

## 5. Polling with a time limit

1. A loop `while (!(sr & READY)) {}` waits forever if the device is broken. A watchdog (a timer that resets the device) then hides the cause. Use a limit.
2. Return `bool` (or an error code). Let the caller decide. `[[nodiscard]]` makes the compiler warn when the caller ignores the result.
3. Read the register in each iteration with one access. If the code needs two flags, read the register one time into a local variable. Test the local copy. Two reads can see two different values.
4. For a real timeout, compare against a hardware timer (ticks). Do not compare against a loop counter, because loop speed depends on the compiler and the clock. This module uses a loop counter so that tests are deterministic.

```c
bool uart_putchar(uart_regs *uart, char c)
{
    for (unsigned i = 0; i < UART_POLL_LIMIT; i++) {
        if (uart->sr & UART_SR_TX_READY) {
            uart->dr = (uint8_t)c;
            return true;
        }
    }
    return false;
}
```

5. The data register must be written as a whole. Cast `char` to `uint8_t` first. A negative `char` converted to `uint32_t` sets all upper bits.
6. When you read a received byte, mask it: `uart->dr & 0xFFu`. Real UARTs put error flags in the upper bits of the data register.
7. Interrupt-driven or direct memory access (DMA) I/O replaces polling when the CPU must do other work. Polling is simple and correct for start-up code and for logs.

Source: practice. The `char` conversion rule is from the C standard (integer conversions; NOT fetched).

## 6. Read-modify-write (RMW)

1. To change some bits of a register, read it, clear the field, set the new value, and write it. Do one read and one write.
2. Mask the new value with the field mask. A too large value then cannot damage the neighbor field.
3. Do not write `reg |= a; reg |= b;` for two changes of the same register. That is two RMW steps and two device accesses. Build the final value in a local variable and write once.
4. RMW is not atomic. If an interrupt changes the same register between your read and your write, the change is lost. Some chips give "set" and "clear" aliases (write 1 to set, write 1 to clear) or atomic bit-band regions. Use them if the manual lists them.
5. Some status bits are "write 1 to clear". An RMW on such a register clears every flag that was set when you read. Write only the bit you want to clear: `sr = FLAG;`.
6. Some registers have read-only or reserved bits. Preserve the reserved bits with RMW. Do not write 0xFFFFFFFF.

```c
void reg_modify(volatile uint32_t *reg, uint32_t mask, uint32_t value)
{
    uint32_t v = *reg;
    v &= ~mask;
    v |= value & mask;
    *reg = v;
}

constexpr unsigned UART_CR_BAUD_SHIFT = 8;
constexpr uint32_t UART_CR_BAUD_MASK  = 0xFFu << UART_CR_BAUD_SHIFT;

void uart_set_baud(uart_regs *uart, uint8_t div)
{
    reg_modify(&uart->cr, UART_CR_BAUD_MASK, (uint32_t)div << UART_CR_BAUD_SHIFT);
}
```

7. The mask applies after the shift. A common bug is `((uint32_t)div << 8) & 0xFF`. This is always zero, because the shift moves the bits out of the mask. The old version of this module had this bug in `uart_init`. Test the register value in a test, not only the demo output.

Source: practice. Bit operations were checked by the module tests (see Verification status).

## 7. Bit-fields for registers: do not

1. The order of bit-fields inside a unit and their padding are implementation-defined. A different compiler can give a different layout.
2. The compiler can read or write a wider unit than the field. This can read a register that has a side effect, or write neighbor bits.
3. GCC advises you to avoid `volatile` bit-fields for hardware access.
4. Use masks and shifts, as in this module. Use one `constexpr` mask and one shift per field.

Source: https://en.cppreference.com/w/c/language/bit_field (checked: layout, bit order, and allocation unit are implementation-defined; no address of a bit-field). https://gcc.gnu.org/onlinedocs/gcc/Volatiles.html (checked: avoid volatile bit-fields, accesses may be combined across a storage unit).

## 8. Testing driver code on a host

1. Pass the register block as a parameter. In a test, declare a plain `uart_regs` object in RAM and use it as the "device".
2. Preload the status register to simulate the hardware state (`sr = UART_SR_TX_READY`). Run the driver. Then check the data register and the control register.
3. Test the failure path. Leave the flag clear. Check that the function returns `false` and does not write the data register.
4. A host test cannot show that a `volatile` qualifier is present at run time. It can check the type with `_Generic`:

```c
uart_regs fake;
bool dr_is_volatile = _Generic(&fake.dr, volatile uint32_t *: true, default: false);
```

5. A fake does not change its status by itself. For a loop that waits for a device reaction, use a hook function that the test can set. Or run a second thread that behaves like the device. In that case, use atomics in the fake. This module avoids both.
6. Run the same tests with `-fsanitize=address,undefined` to find a bad pointer or a misaligned access.
7. Run a build with `-O2` too. Missing `volatile` bugs often appear only with optimization. This module's tests use `-g` and no optimization. Run `make CFLAGS="-std=c23 -O2 -Wall -Wextra -Wpedantic"` also.

Source: practice. The `_Generic` check compiled and passed with GCC 14.2.

## 9. Other legal uses of `volatile`

1. `volatile sig_atomic_t` for a flag that a signal handler sets (see `<signal.h>`). The type is the only object type a signal handler may assign to portably in a conforming program.
2. Variables in a function that calls `setjmp` and that must keep their values after `longjmp` must be `volatile`.
3. Disabling an optimization in a micro-benchmark: a `volatile` result variable keeps the computation. Use `asm volatile` barrier tricks or benchmark libraries for serious work.
4. A variable shared between an interrupt handler and main code on a single-core microcontroller needs `volatile`. Then the main loop re-reads it. A multi-step update still needs the interrupt masked. On a multi-core CPU or with threads, use `_Atomic`.
5. Do not use `volatile` as a substitute for a mutex, for atomics, or for memory barriers.

Source: https://en.cppreference.com/w/c/language/volatile (checked: `volatile sig_atomic_t`, `setjmp`/`longjmp`, benchmark use, and "use atomics for threads").

## 10. C23 notes for `volatile`

1. C23 states that an array type and its element type are always identically qualified. Before C23, a `volatile` array that came from a `typedef` had volatile elements. However, the array type itself was not qualified. Converting a `volatile` array to `void *` is now an error.
2. `constexpr` objects cannot be `volatile`. A register address is not a `constexpr` pointer to a device unless the value is a constant integer converted at run time.
3. `static_assert`, `constexpr`, `bool`, `nullptr`, and `[[nodiscard]]` are used in this module.

Source: https://en.cppreference.com/w/c/language/volatile (checked: the two C23 array changes). The `constexpr` limit was NOT checked.

## Coming from another language

- Java: `volatile` there is about visibility and ordering between threads. In C it is about not removing accesses (device registers). It does not give thread safety in C.
- Rust: `core::ptr::read_volatile` and `write_volatile` match C `volatile` accesses. Rust has no `volatile` qualifier on types.
- Python and JavaScript: no equivalent. Memory is never mapped to a device.

## Project tasks

1. **Volatile registers.** Goal: add `volatile` to each member of `uart_regs` in `uart.h`. Tests: `_Generic` finds `volatile uint32_t *` for `dr`, `sr`, `cr`. Hint: the sizes and offsets are already checked by the tests.
2. **Read-modify-write.** Goal: implement `reg_modify` in `uart.c`. Hint: one read, one write, mask the value. Tests: a value outside the mask is ignored and the other bits stay.
3. **Initialize.** Goal: implement `uart_init` so that `CR` is `TX_ENABLE | RX_ENABLE | (div << 8)`. Hint: shift first, and do not mask after the shift. Tests: div 16 gives `0x1003`, div 255 gives `0xFF03`, and the status register stays the same.
4. **Set the baud.** Goal: implement `uart_set_baud` with `reg_modify`. Tests: the enable bits stay when the divisor changes.
5. **Send a byte.** Goal: implement `uart_putchar` with a poll limit. Tests: with TX_READY clear it returns `false` and the data register stays 0. With TX_READY set it writes the byte.
6. **Receive a byte.** Goal: implement `uart_getchar`. Tests: with RX_READY clear it returns `false` and leaves `*out` alone. With RX_READY set it returns the low 8 bits of the data register.
7. **Send a string.** Goal: implement `uart_puts`. Tests: it returns 0 when the device is not ready, 3 for `"abc"` when it is ready, and 0 for the empty string.

## Run the tests

```
cd solution && make test
```

Expected result for `solution/`: `32 passed, 0 failed`. The unchanged starter in `project/` gives `9 passed, 23 failed` and a non-zero exit code.

## Common mistakes

- Forget `volatile`. The code works at `-O0` and hangs at `-O2`.
- Mask after the shift (`(div << 8) & 0xFF`). The field is always 0.
- Read a status register two times when one read is enough. Or read a clear-on-read register by accident, for example in a debugger watch or in a log line.
- Write a whole register with `=` when only one field must change.
- Use `volatile` and think that the code is thread safe.
- Use a bit-field to describe a hardware register.

## Going further

- Add an `uart_flush` function that waits until a TX_EMPTY flag is set, with a time limit.
- Add error flags in the upper bits of the data register (overrun, framing). Make `uart_getchar` return an error code.
- Add a general-purpose input and output (GPIO) block with set, clear, and toggle registers. Write a test for each.
- Write a fake device in a second thread with `_Atomic` registers. Test a blocking `uart_getchar`.

## Verification status

Run on 2026-12-14 with GCC 14.2.0 (Debian, glibc 2.41):

- `solution/`: `make test` gave `32 passed, 0 failed`. `make asan` gave `32 passed, 0 failed`. `make` and `./uart_demo` printed `CR after init: 0x00001003`, `sent 2 bytes, last on DR: i`, `RX byte: A`.
- `project/`: `make` builds with 0 warnings. `make test` gave `9 passed, 23 failed`, exit code 2.
- Assembler output for the polling loop and the double store: `gcc -std=c23 -O2 -S` as described in section 2.
- `solution/`: `make CFLAGS="-std=c23 -O2 -Wall -Wextra -Wpedantic" test` gave `32 passed, 0 failed`.
- clang 19: NOT RUN for this module.

## Sources

- https://en.cppreference.com/w/c/language/volatile : meaning of `volatile`, struct qualification, what it does not provide, intended uses, C23 array change (checked).
- https://gcc.gnu.org/onlinedocs/gcc/Volatiles.html : GCC access rules, compiler barrier, bit-field advice (checked).
- https://en.cppreference.com/w/c/language/bit_field : bit-field layout (checked).
- Not checked against a source: the ARM barrier names (`dmb`, `dsb`, `isb`), the write-1-to-clear register style (common in vendor manuals), and the real-timeout advice. The `constexpr` limit in section 10 was also NOT checked. The C standard rule for `char` conversion was NOT fetched.

Content without a source is the author's own design.
