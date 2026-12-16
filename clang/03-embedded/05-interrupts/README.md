# Interrupts and Interrupt Service Routines in C23 (Simulated Controller)

> **Level:** Intermediate · **Time:** 4-5 hours · **Tested with:** ISO C23 (`-std=c23`), GCC 14.2

## What you will build

You build a simulated interrupt controller for a central processing unit (CPU) with two interrupt lines: a timer and a universal asynchronous receiver/transmitter (UART). The controller has priorities, masking, nesting, a global interrupt switch, and a latency measurement. On top of it, you write the interrupt service routines (ISRs) for the timer and the UART. You also write a ring buffer for received bytes, and the main-loop functions that read shared data inside critical sections. All tests run on a normal computer.

## What you will learn

- Explain what happens in hardware and software when an interrupt occurs.
- Write ISRs that are short and that share data with the main loop in a safe way.
- Explain priority-based preemption and nesting, and show it in a test.
- Use a critical section (disable and restore interrupts) in the correct form.
- Choose between `volatile`, `sig_atomic_t`, and `_Atomic` for shared data.
- Measure interrupt latency and nesting depth in a simulation.

## Before you start

Prerequisites (skills):

- You can use function pointers in C (`typedef void (*fn)(void);`).
- You know what `volatile` means for a variable that code outside the current function can change.
- You can write a ring buffer with a head index and a tail index.
- You can run `gcc` and `make`.

Setup:

1. Check that you have GNU Compiler Collection (`gcc`) 14 or newer, or the Clang compiler (`clang`) 19 or newer, and `make`.
2. Open the `project` folder and run these commands:

```
cd project
make test      # builds and runs the tests; they fail until you finish the tasks
make           # builds the demo ./irq_demo
make asan
make clean
```

3. Use the same commands in the `solution/` folder. The finished code is in `solution/`.

## 1. What an interrupt is

Each section ends with a Source line. "Checked" means the fact was read in that source or run with GCC 14.2. Facts about real CPUs that were not read in a document are marked.

1. An interrupt is a signal from hardware (a timer, a UART, a pin). It makes the CPU stop the code that runs now. The CPU saves a small part of its state and runs a function (the ISR). When the ISR returns, the CPU restores the state and continues the first code.
2. Polling checks a status flag in a loop. An interrupt lets the CPU do other work or sleep until the event comes. It also gives a bounded reaction time to events that must not be missed (for example, a byte in a small UART buffer).
3. An exception is the general name for a CPU event (fault, system call, interrupt). An interrupt is an exception that comes from outside the running code.
4. The ISR runs in "interrupt context". The main code runs in "thread context". On a small system, there is no scheduler. Interrupt context can interrupt thread context at any instruction. Thread context never interrupts an ISR.
5. Your code does not call the ISR. Its address is stored in the vector table (the table at a fixed address, with one entry for each interrupt source). The hardware reads the table, so your program has no `call` to the ISR.

Source: general architecture knowledge. ARM Cortex-M3 Devices Generic User Guide, exception model (NOT checked: the ARM documentation page returned no text through the fetch tool on 2026-12-14). Related facts for signals: https://en.cppreference.com/w/c/program/sig_atomic_t (checked).

## 2. What the hardware does (Cortex-M as an example)

1. Entry: the CPU saves 8 registers (R0 to R3, R12, link register (LR), program counter (PC), xPSR) on the current stack. It reads the handler address from the vector table, and it runs the handler. The compiler does not need a special attribute on Cortex-M. The hardware stacks the registers that the C calling convention lets a function change. (From ARM documentation, NOT checked here.)
2. Exit: the handler returns with a special value in LR (`EXC_RETURN`). The hardware then unstacks the registers. On Cortex-M, a plain C function return does this.
3. Priority: each interrupt has a priority number. A lower number means a higher priority. An interrupt with a higher priority preempts the running ISR (nesting). An interrupt with an equal or lower priority waits. It stays "pending".
4. Pending bit: a hardware latch that remembers that the interrupt occurred. If the same interrupt occurs again before the first one runs, there is still one pending bit. Events are lost. A design must tolerate this. Count in hardware, or read all data in one ISR run.
5. Masking: each interrupt can be enabled or disabled. A global mask (`PRIMASK` on Cortex-M) disables all interrupts that have a configurable priority. A masked interrupt that occurs stays pending. It runs after the unmask.
6. Tail-chaining: when one ISR ends and another is pending, the CPU skips the unstack and stack steps. This is an ARM feature (NOT checked).
7. The simulation in this module has the same rules: a pending bit, an enable bit, a priority, a global mask, and nesting when a higher priority arrives during an ISR. It does not simulate stacking.
8. Other CPU families differ. AVR has a global `I` flag and fixed priorities by vector order. x86 uses the interrupt descriptor table (IDT) and the advanced programmable interrupt controller (APIC). RISC-V has the platform-level interrupt controller (PLIC) and the core-local interrupt controller (CLIC). The ISR rules in this module are the same.

Source: CPU behavior is from ARM documentation and common knowledge (NOT checked here). The simulation was tested with the module tests.

## 3. The ISR function and the vector table in C

1. On Cortex-M, a handler is a plain function: `void TIMER_IRQHandler(void)`. Name and place it as the linker script or the vendor start-up file expects.
2. On other targets, GCC needs `__attribute__((interrupt))` (AVR, RISC-V, x86 with `-mgeneral-regs-only`). The attribute makes the compiler save all registers that the handler uses. It also makes the compiler use the return-from-interrupt instruction. C23 allows the same attribute with `[[gnu::interrupt]]` on GCC (NOT checked for each target).
3. A vector table in C is an array of function pointers in the `.vectors` section. The linker script puts that section at the start of flash memory:

```c
typedef void (*isr_func)(void);

[[gnu::section(".vectors"), gnu::used]]
const isr_func vector_table[] = {
    (isr_func)&_estack,   // 0: initial stack pointer
    reset_handler,        // 1: reset
    nmi_handler,          // 2: non-maskable interrupt
    hardfault_handler,    // 3: hard fault
    // ... then one entry for each peripheral interrupt
};
```

4. In this module, the table is a run-time array in the simulator (`irq_register`). The dispatcher indexes it by interrupt number.
5. A default handler (an endless loop or a reset) for each unused vector is a good practice. An unexpected interrupt then does not jump to address 0.
6. Handlers that you do not implement can be weak aliases of the default handler. Use this form (GCC; NOT compile-checked here): `void NMI_Handler(void) [[gnu::weak, gnu::alias("Default_Handler")]];`

Source: practice. GCC attribute names: https://gcc.gnu.org/onlinedocs/gcc/Common-Function-Attributes.html (NOT fetched).

## 4. Rules for writing an ISR

1. Keep the ISR short. Do the minimum that the hardware needs: read the data and clear the interrupt flag. Then set a flag or push data to a queue. Do the rest in the main loop ("deferred work", or the "top half and bottom half" split).
2. Do not block. Do not wait for another interrupt, do not call `delay`, and do not use a polling loop without a limit.
3. Do not call `malloc`, `free`, `printf`, or any function that takes a lock or that is not reentrant. A function is reentrant when two overlapping calls (one from an ISR) cannot damage each other.
4. Clear the interrupt source in the right order. If you forget the clear, the ISR runs again at once and forever. This is an "interrupt storm". If you clear after you return from the ISR, the ISR can run twice.
5. Keep the stack use small. Each nested level uses stack: the stacked registers (32 bytes on Cortex-M) plus the locals of the handler. Count the worst-case nesting depth (the number of priority levels) in the stack size.
6. Do not do floating-point math in an ISR unless you know how the floating-point unit (FPU) context is saved. On Cortex-M4F, the FPU context is saved lazily.
7. Use `static` for the ISR and the data that only it uses. Give shared data a clear owner. One writer and many readers is much easier to manage than two writers.
8. A flag is better than a long calculation. A counter is better than a flag when an event can happen twice before the main loop looks.
9. Measure the time in the ISR with a hardware timer or with the cycle counter. Check the result against the time between two interrupts.

Source: practice (embedded design guides). Not tied to one document.

## 5. Sharing data between an ISR and the main code

The central problem: the ISR can run between any two instructions of the main code.

1. Visibility: without `volatile`, the compiler can keep the value in a register. The main loop then never sees the change. Add `volatile` to every variable that an ISR writes and the main code reads, or the other way. Every access is then a real load or store.
2. Atomicity: a read or a write can take more than one instruction. A 64-bit counter on a 32-bit CPU takes two loads. The ISR can change the counter between the loads. The main code then reads half of the old value and half of the new value. This is a "torn read". A read-modify-write such as `x++` is three steps: load, add, and store. An ISR between these steps is lost.
3. The simple correct fix is a critical section. Disable interrupts, do the access, and restore the old state. Keep the critical section short, because interrupts are delayed.
4. Restore the old state. Do not enable interrupts. A function that is called with interrupts already disabled must not enable them when it ends. Save the old state first:

```c
bool was = irq_save_disable();   // returns whether interrupts were enabled
uint64_t t = system_ticks;
irq_restore(was);                // enables only if they were enabled before
```

5. A nested critical section works because each level restores what it saw. A version that always enables at the end breaks the outer section.
6. When interrupts are enabled again, a pending interrupt runs at once. In the simulation, `irq_restore` calls the dispatcher.
7. Alternatives to a critical section:
   1. A single-word flag: a store and a load of a type that the CPU accesses in one instruction is atomic on most CPUs. C guarantees this only for `sig_atomic_t` (signal handlers) and for atomic types.
   2. `_Atomic` types and `<stdatomic.h>`: `atomic_fetch_add` and `atomic_load` are atomic against interrupts when the type is lock-free. Check `ATOMIC_INT_LOCK_FREE == 2`. A type that is not lock-free uses a lock. A lock in an ISR can deadlock (two operations wait forever for each other's lock). `atomic_signal_fence` is the fence between a thread and a signal handler (or an ISR) on the same CPU. Support for `<stdatomic.h>` in freestanding builds depends on the toolchain.
   3. A single-producer single-consumer ring buffer: only the ISR writes `tail`, and only the main code writes `head`. The data store must happen before the `tail` store. With a plain `volatile` and a single core, a compiler barrier is enough. On a core with a write buffer, or on several cores, use release and acquire atomics.
   4. Double buffering and sequence counters ("seqlock") for larger data.
8. `volatile` is not enough for `x++`. It also does not order accesses to other data. Do not use it as a lock.

```c
static volatile uint64_t system_ticks;   // written by the timer ISR

uint64_t app_ticks(void)
{
    bool was = irq_save_disable();
    uint64_t t = system_ticks;
    irq_restore(was);
    return t;
}
```

9. On a 64-bit host, the 64-bit read in this snippet is one instruction. A test cannot show a torn read. The test checks the behavior around the critical section: the state is restored, and pending ISRs run after the restore.

Source: https://en.cppreference.com/w/c/atomic (checked: `atomic_flag` is the only type that must be lock-free; `ATOMIC_*_LOCK_FREE` macros; `atomic_signal_fence` is the fence between a thread and a signal handler; `__STDC_NO_ATOMICS__`; C23 removes `ATOMIC_VAR_INIT`). https://en.cppreference.com/w/c/program/sig_atomic_t (checked: `volatile sig_atomic_t` for handler communication). https://en.cppreference.com/w/c/language/volatile (checked: no atomicity, no ordering). Torn 64-bit read on 32-bit CPUs: common knowledge (NOT checked).

## 6. Priorities, preemption, and nesting

1. Rule: an interrupt preempts the running code only when its priority number is lower than the current priority. The current priority is the priority of the running ISR. In the main code, the current priority is "idle", the lowest.
2. A lower-priority interrupt that arrives during an ISR stays pending. When the ISR ends, the CPU takes the pending interrupt with the best priority, if it beats the current priority.
3. Nesting depth is the number of ISRs that are active at the same time. The maximum depth is bounded by the number of different priority levels. Use the depth to size the stack.
4. In the simulation, `irq_trigger` calls the dispatcher. If an ISR calls `irq_trigger` on a line with a better priority, the dispatcher runs recursively. This is the nested call. For a worse priority, the dispatcher returns at once. The outer loop runs the interrupt after the first ISR ends.
5. Priority inversion: a high-priority ISR waits for a resource that a low-priority ISR holds. Avoid shared locks in ISRs. A critical section is the shortest possible hold.
6. Equal priorities do not preempt each other. Give two interrupts the same priority when they share data without a critical section.
7. Cortex-M also has priority grouping (preemption priority and sub-priority) and `BASEPRI` (mask only below a level). These are real-hardware details. The simulation leaves them out.

```c
// dispatcher core: choose the best pending, enabled line that beats current_priority
for (int i = 0; i < IRQ_COUNT; i++) {
    if (!lines[i].pending || !lines[i].enabled) continue;
    if (lines[i].priority >= current_priority) continue;
    if (best < 0 || lines[i].priority < lines[best].priority) best = i;
}
```

Source: simulation behavior was tested (nesting order 21, 10, 22 in `test_nesting`; deferred order 11, 12, 20 in `test_no_preempt_by_lower`). Real priority rules: ARM documentation (NOT checked).

## 7. Latency and jitter

1. Interrupt latency is the time from the hardware event to the first instruction of the ISR. It has these parts: the instruction that is running (some take many cycles), the time with interrupts masked (a critical section), the time of a higher-priority ISR, and the hardware entry time (stacking: 12 cycles on Cortex-M3, NOT checked here).
2. Worst-case latency matters more than the average. A design must meet a deadline in the worst case. The worst case for an interrupt is about: the longest critical section, plus the sum of all higher-priority ISRs that can run first, plus the entry time.
3. Jitter is the variation of the latency.
4. The simulation counts time in ticks. `irq_advance(n)` moves time. The latency of a run is the time between the trigger and the start. `irq_max_latency` returns the maximum. A test advances time while interrupts are masked, and then checks the result.
5. In real code, measure with a free-running hardware timer. Read the timer at the trigger (a pin toggles) and at the ISR start.
6. To reduce latency, do these things: shorten critical sections, give the interrupt a higher priority, keep ISRs short, put the ISR code in random-access memory (RAM) or tightly coupled memory, and avoid flash wait states.

Source: practice. Cycle numbers for Cortex-M are NOT checked.

## 8. The two ISRs of this module

1. Timer ISR: it increments a tick counter and sets a flag every 5th tick (`TIMER_FLAG_PERIOD`). The main code takes the flag with `app_take_timer_flag`. This function reads and clears the flag in one critical section. Without the critical section, a tick between the read and the clear would set a flag that the main code then clears. This is a lost event.
2. UART ISR: it reads the data register once and pushes the byte into a 16-slot ring buffer. If the buffer is full, it counts an overflow and drops the byte. The main code pops bytes with `app_read_byte` inside a critical section.
3. Read a hardware data register only once in the ISR. A read can remove the byte from the receiver.
4. Counting overflows is better than ignoring them. A counter shows a problem in a log or a test.
5. The ring buffer keeps one slot free. Empty is `head == tail`. Full is `(tail + 1) % N == head`. The size is 16, so 15 bytes fit.
6. A larger buffer or a higher interrupt priority prevents overflows. Direct memory access (DMA) removes the ISR for each byte.

```c
void uart_isr(void)
{
    uint8_t byte = uart_hw_dr;
    size_t next = (rx_tail + 1) % RX_BUF_SIZE;
    if (next == rx_head) {
        rx_overflows++;
        return;
    }
    rx_buf[rx_tail] = byte;
    rx_tail = next;
}
```

Source: design from this course; tested (`test_uart_overflow`: 19 bytes in, 15 kept, 4 overflows).

## 9. Interrupts on a hosted system: signals

1. A POSIX signal is the closest thing to an interrupt on Linux. A signal handler can run between any two instructions of the main thread. POSIX is the Portable Operating System Interface.
2. The same rules apply. Keep the handler short. Share only `volatile sig_atomic_t` objects (or lock-free atomics). Do not call functions that are not async-signal-safe (for example, `printf` or `malloc`). `write` and `_exit` are safe.
3. `sig_atomic_t` is an integer type. It can be accessed as an atomic entity, even in the presence of asynchronous interrupts by signals.
4. A handler that sets a flag:

```c
#include <signal.h>

static volatile sig_atomic_t got_signal;

static void on_sigint(int signo)
{
    (void)signo;
    got_signal = 1;
}
```

5. Use `sigaction`, not `signal`, in portable POSIX code. To protect a critical section, block signals with `sigprocmask` or `pthread_sigmask`.

Source: https://en.cppreference.com/w/c/program/sig_atomic_t (checked: the type, the `volatile` use, the example). The list of async-signal-safe functions is in `man 7 signal-safety` (NOT fetched).

## 10. Testing interrupt code on a host

1. Make the controller a library with a small application programming interface (API): trigger, enable, mask, priority. Real hardware access sits behind the same API in the target build.
2. Make time a parameter (`irq_advance`), not a call to a real clock. Then the tests are deterministic.
3. Test the order of ISR calls with a log array that each handler writes to. This proves priority and nesting.
4. Test masking. Trigger the interrupt while it is masked, and check that nothing ran. Restore the mask, and check that the ISR ran.
5. Test nested critical sections. The outer state must come back.
6. Test the overflow and empty cases of every queue.
7. One deterministic test cannot show real race conditions. Use code review, a simulator that can interrupt at chosen points, or stress runs on hardware.
8. Run `make asan`. The address and undefined behavior sanitizers find bad indexes.

Source: practice; the tests of this module use points 2 to 6.

## 11. C23 features in this module

1. `enum irq_id { IRQ_TIMER, IRQ_UART, IRQ_COUNT };` The last name is the count.
2. `constexpr` constants for sizes and priorities.
3. `bool`, `true`, and `false` are keywords. The compound literal `(irq_line){ .priority = i }` resets a struct.
4. `static_assert`, `nullptr`, and `[[maybe_unused]]` are standard in C23.
5. The `[[gnu::used]]` and `[[gnu::section]]` attribute syntax of GCC works in C23 mode.

Source: https://en.cppreference.com/w/c/language/constexpr (NOT fetched). All features compile with GCC 14.2 in `-std=c23 -Wpedantic`.

## Coming from another language

- Java, JavaScript: an event handler is called by a runtime in the same thread, after the current code finishes. An ISR can run in the middle of your code, between two instructions.
- Python: signal handlers run between bytecodes in the main thread. An ISR is more extreme: it can interrupt a single line.
- Rust: `static mut` data that an ISR shares needs `unsafe` or a `Mutex<RefCell<>>` of critical sections. This is the same critical-section idea.

## Project tasks

1. **Trigger and enable.** Goal: in `irqsim.c`, make `irq_trigger` set the pending bit and record the trigger time (only if the line is not pending yet). Make `irq_trigger` and `irq_enable` call `dispatch()`. Tests: a disabled line stays pending, and `irq_enable` runs a pending ISR.
2. **Dispatcher.** Goal: implement `dispatch()`. Choose the best pending, enabled line that beats the current priority. Update the latency, run the handler, restore the priority, and repeat. Tests: priority order, a changed priority, nesting order (21, 10, 22), no preemption by a lower priority (11, 12, 20), maximum nesting depth, and run counts.
3. **Critical section.** Goal: implement `irq_save_disable` and `irq_restore`. Tests: nested sections restore the right state, and a pending interrupt runs after the outer restore. Latency test: 4 ticks of latency are reported.
4. **Timer ISR.** Goal: in `app.c`, increment `system_ticks` and set `timer_flag` every 5th tick. Tests: 4 triggers give no flag, and the 5th trigger gives the flag.
5. **UART ISR.** Goal: push `uart_hw_dr` in the ring buffer. Count an overflow when the buffer is full. Tests: two bytes in order. With 19 bytes, 15 stay and 4 overflows are counted. A byte that arrives while interrupts are masked is stored after the restore.
6. **Safe reads.** Goal: implement `app_ticks` and `app_take_timer_flag` with critical sections. Tests: the values are right, and interrupts are enabled again after the call.
7. **Queue access.** Goal: implement `app_read_byte` and `app_rx_count` with critical sections. Tests: an empty read returns `false`, bytes come out in order, and the count is right.

## Run the tests

```
cd solution && make test
```

The expected result for `solution/` is `55 passed, 0 failed`. The unchanged starter in `project/` gives `18 passed, 37 failed` and a non-zero exit code.

## Common mistakes

- Enable interrupts at the end of a critical section without restoring the old state.
- Forget `volatile` on a variable that the ISR changes.
- Read and clear a flag in two separate steps.
- Do a long calculation or call `printf` in an ISR.
- Forget to clear the interrupt source, or read a clear-on-read register twice.
- Assume that a 64-bit access or a read-modify-write access is atomic.

## Going further

- Add a third interrupt (a GPIO button) with debouncing in the main loop.
- Add a stack-use model. Each nesting level uses 32 bytes plus a locals size. Report the worst case.
- Replace the critical section in `app_read_byte` with a lock-free single-producer single-consumer ring buffer that uses `_Atomic` indexes. Check `ATOMIC_*_LOCK_FREE` for your target.
- Write a POSIX version with `sigaction`, `SIGALRM`, and `setitimer` that uses `volatile sig_atomic_t`.

## Verification status

Run on 2026-12-14 with GCC 14.2.0 (Debian, glibc 2.41):

- `solution/`: `make test` gave `55 passed, 0 failed`. `make asan` gave `55 passed, 0 failed`. `./irq_demo` printed two timer flags (ticks 5 and 10), the bytes `A`, `E`, `I`, and `timer runs: 12, uart runs: 3`.
- `project/`: `make` builds with 0 warnings. `make test` gave `18 passed, 37 failed`, exit code 2.
- Real hardware, `[[gnu::interrupt]]`, weak aliases, `sigaction` example: NOT RUN.
- clang 19: NOT RUN for this module.

## Sources

- https://en.cppreference.com/w/c/atomic : atomics, lock-free macros, `atomic_signal_fence`, `__STDC_NO_ATOMICS__` (checked, section 5).
- https://en.cppreference.com/w/c/program/sig_atomic_t : `sig_atomic_t` with `volatile` (checked, sections 5, 9).
- https://en.cppreference.com/w/c/language/volatile : `volatile` limits (checked, section 5).
- https://en.cppreference.com/w/c/language/constexpr : C23 `constexpr` (NOT fetched, section 11).
- https://gcc.gnu.org/onlinedocs/gcc/Common-Function-Attributes.html : GCC attribute names (NOT fetched, section 3).
- Not checked: ARM Cortex-M exception model (stacking, tail-chaining, priorities, `PRIMASK`, `BASEPRI`) because the ARM documentation page returned no text. Source title: ARM Cortex-M3 Devices Generic User Guide, exception model. GCC `interrupt` attribute for each target. The `man 7 signal-safety` list. Cycle counts.

Content without a source is the author's own design.
