# A Sensor Driver in C23: Bus Abstraction, Frames, CRC-8, and Error Handling

> **Level:** Intermediate · **Time:** 4-5 hours · **Tested with:** ISO C23 (`-std=c23`), GCC 14.2

## What you will build

You will build a driver for a temperature sensor. The sensor sits on a two-wire bus (I2C). The driver talks to the bus through a small table of function pointers. The same code runs on real hardware and on a test fake.

The driver checks the device identity (ID). It resets and configures the sensor. It reads 16-bit samples into a ring buffer. It converts the samples to milli-degrees Celsius and averages them. It packs a sample in a 6-byte frame with a CRC-8 checksum. A second function checks and unpacks such a frame.

Error cases have their own status codes. These cases are: no acknowledge, timeout, wrong ID, bad frame, and bad checksum.

## What you will learn

- Hide hardware access behind an interface of function pointers (dependency injection) so that tests can replace it.
- Design a status-code application programming interface (API) and map low-level errors to it.
- Implement CRC-8 and use a published check value to test it.
- Convert a fixed-point two's complement value without undefined behavior.
- Build and parse a binary frame with a sync word, a length, and a checksum.
- Test driver code with a fake device that can fail on demand.

## Before you start

**Prerequisites:**

- You can write functions that take a pointer and a length and that return a status code.
- You can use `struct`, `enum`, and function pointers.
- You can use the bitwise operators. You know the difference between a signed and an unsigned integer.
- You can run `gcc` and `make`.

**Setup:**

1. Install `gcc` 14 or newer (or `clang` 19 or newer) and `make`.
2. Run these commands:

```
cd project
make test      # builds and runs the tests; they fail until you finish the tasks
make           # builds the demo ./sensor_demo
make asan
make clean
```

The finished code is in `solution/`. Use the same commands there. The fake device (`fake_bus.c`) is part of both folders. It is not an exercise.

## 1. I2C in one page

Each section ends with a Source line. "Checked" means the fact was read in that source or run with GCC 14.2. The sensor in this module is invented for the course. It has the register style of common I2C temperature chips.

1. I2C is a two-wire bus: SCL (clock) and SDA (data). A controller starts each transfer. One or more targets answer. Older texts say "master" and "slave".
2. A transfer starts with a START condition. SDA goes low while SCL is high. Then the 7-bit target address and a read/write bit follow. Then data bytes follow. The transfer ends with a STOP condition.
3. After each byte, the receiver pulls SDA low for one clock to acknowledge (ACK). If it does not, the sender sees a not acknowledge (NACK). A NACK after the address means "no device at this address, or the device is busy". A NACK on a data byte can mean that the device refused the data.
4. A register read is usually this: write the register number, then (repeated START) read N bytes. A register write is this: write the register number, then the value.
5. Typical errors are: NACK (wrong address, device in reset), timeout (a target holds SCL low, "clock stretching" without end, or the bus is stuck low), and arbitration loss on a multi-controller bus.
6. A stuck bus is a bus where a target holds SDA low after it lost its place. Toggle SCL up to 9 times, then send a STOP, to clear it. A driver can offer this recovery. This module only reports the error.
7. The driver does not need the electrical details. It needs two operations: write one register and read N registers. Both return a code: OK, NACK, or timeout.

Source: NXP, UM10204 I2C-bus specification and user manual, https://www.nxp.com/docs/en/user-guide/UM10204.pdf (NOT fetched: all points in this section come from general knowledge of the protocol).

## 2. Hardware abstraction with a table of function pointers

1. A driver that calls `i2c_read(...)` directly cannot be tested without hardware. Pass the bus to the driver as data. Use a struct of function pointers and a context pointer.
2. This is the Strategy pattern. In this pattern, the behavior is chosen at run time through an interface. It is also a small form of "ports and adapters". The driver is the core. The bus is a port. A real I2C peripheral or a fake is an adapter.
3. The context pointer (`void *ctx`) carries the state of the adapter. For example, it holds a universal asynchronous receiver-transmitter (UART) handle or a fake device. Each function gets it as the first argument. This is the C way of "this".
4. Keep the table `const` where you can. It is then placed in read-only memory. It cannot change by mistake.
5. The driver checks that all three functions exist when it starts. It returns `SENSOR_ERR_ARG` otherwise. A missing function is a programming error. It is found early.
6. Delays also go through the bus table (`delay_ms`). A busy loop in the driver would make tests slow and non-deterministic. A fake only adds the time to a counter. The test can check that the required delay was requested.
7. The same technique works for general-purpose input/output (GPIO), serial peripheral interface (SPI), a clock, or a flash chip. It is the usual way to test C code that talks to hardware.

```c
typedef struct i2c_bus {
    int (*write_reg)(void *ctx, uint8_t addr, uint8_t reg, uint8_t val);
    int (*read_regs)(void *ctx, uint8_t addr, uint8_t reg, uint8_t *buf, size_t len);
    void (*delay_ms)(void *ctx, unsigned ms);
    void *ctx;
} i2c_bus_t;

sensor_status sensor_init(sensor_ctx_t *ctx, const i2c_bus_t *bus);
```

8. The driver stores the pointer to the bus table, not a copy. The table must live as long as the driver context. A test keeps both on the stack in the same function.
9. A compound literal and designated initializers build the table in one expression:

```c
i2c_bus_t fake_sensor_bus(fake_sensor *f)
{
    return (i2c_bus_t){ .write_reg = fake_write, .read_regs = fake_read,
                        .delay_ms = fake_delay, .ctx = f };
}
```

Members that you do not name are set to zero (null pointers). C23 also allows an empty initializer `{}`.

Source: https://en.cppreference.com/w/c/language/struct_initialization (checked: designated initializers, omitted members are empty-initialized, C23 `{}`). The design pattern names are standard software-design vocabulary (NOT tied to a source).

## 3. Status codes and error handling

1. Use one `enum` for all results of the driver. Return `SENSOR_OK` (zero) for success. Then `if (status)` means "error".
2. Map low-level errors to driver errors in one place (`from_bus`). The rest of the code does not know about bus codes.
3. Distinguish the cases that need a different reaction. Argument errors are a bug in the caller. NACK and timeout are hardware problems. Retry, or report them. A wrong ID means the wrong chip is on the bus. Do not configure it. A full buffer is flow control. The caller reads faster.
4. Check cheap conditions before you touch the hardware. `sensor_read_temp` tests "buffer full" before the bus read. A full buffer then does not cost a bus transfer. It does not consume a conversion.
5. Do not change the driver state when an operation fails. The tests check that the head and tail do not move on an error.
6. Stop at the first error and return it. Do not continue a configuration sequence with a failed step.
7. A function that returns a string for a status (`sensor_status_str`) helps logs. Use a `switch` over the enum without a `default`. GCC with `-Wall` then warns when you add a new enumerator and forget a case (`-Wswitch`). Return a fallback after the switch for values outside the enum.
8. `[[nodiscard]]` on the functions makes the compiler warn when a caller ignores a status. This module leaves it out so that the starter code compiles without warnings. Add it in real code.
9. Out parameters (`uint16_t *raw`, `int32_t *out`) carry the value. The return value carries the status. Check both pointers for `nullptr`.

```c
static sensor_status from_bus(int rc)
{
    switch (rc) {
    case I2C_OK:      return SENSOR_OK;
    case I2C_TIMEOUT: return SENSOR_ERR_TIMEOUT;
    default:          return SENSOR_ERR_NACK;
    }
}
```

Source: practice. `-Wswitch` behavior: https://gcc.gnu.org/onlinedocs/gcc/Warning-Options.html (NOT fetched; the missing-case warning is in `-Wall`).

## 4. Initialization sequence of a sensor

1. Read the identity register first (`WHO_AM_I`, value `0xBC`). If it is wrong, stop. Writing configuration to an unknown device can damage a different device on the same address.
2. Reset the device. Write the reset bit to the config register. Wait for the power-up time that the data sheet gives (2 ms here).
3. Write the final configuration: continuous conversion, 12-bit resolution. Wait for the first conversion (1 ms here).
4. Only now mark the driver as initialized. Every other function checks the flag. It returns `SENSOR_ERR_NOT_INIT` before that.
5. Set the context to a safe state at the beginning of `sensor_init`. Set initialized to false and the buffer to empty. A failed init then leaves a context that the other functions reject.
6. A real driver also sets a bus speed. It checks for the "device ready" flag with a time limit instead of a fixed delay. It logs each failure.
7. Register constants declared as `constexpr uint8_t` have a type and a scope. They do not pollute the preprocessor name space.

```c
constexpr uint8_t REG_CONFIG = 0x01;
constexpr uint8_t CONFIG_RESET = 1u << 7;
constexpr uint8_t CONFIG_CONTINUOUS = 1u << 6;
constexpr uint8_t CONFIG_RES_12BIT = 0x60;
```

Source: practice and the pattern of data sheets for I2C temperature chips (NOT tied to one document). `constexpr` in C23: compile-checked with GCC 14.2.

## 5. Fixed-point temperature conversion

1. The sensor sends a 16-bit big-endian value. The top 12 bits are a two's complement temperature. One step is 0.0625 degrees Celsius (1/16). The low 4 bits are zero.
2. Floating point is not needed. Work in milli-degrees Celsius (an `int32_t`). 25.0 degrees is 25000.
3. Convert in three steps. First, mask the low 4 bits. Then sign-extend the 16-bit value into an `int32_t`. If bit 15 is set, subtract 0x10000. Then multiply the 12-bit value by 62.5: `v / 16 * 625 / 10`.
4. Why not `(int16_t)raw >> 4`? Converting a value above `INT16_MAX` to `int16_t` is implementation-defined. A right shift of a negative value is also implementation-defined. The version with the explicit subtraction uses only defined behavior.
5. After the mask, the value is a multiple of 16. So `v / 16` has no remainder, and the sign does not matter. Since C99, integer division truncates toward zero. For example, `-7 / 2` is `-3`. The expression `* 625 / 10` also truncates toward zero. One step (0x0010) gives 62 and not 62.5. One step below zero gives -62.
6. Check the extremes. `0x7FF0` (the largest value) gives 127937. `0x8000` (the smallest) gives -128000. The multiplication `2048 * 625` is 1 280 000. That value is far from the `int32_t` limit.
7. Division by zero and `INT_MIN / -1` are undefined behavior. Neither occurs here.
8. Keep temperature in the raw form in the buffer. Convert when you need it. The raw form is exact. Conversions can change in a later version of the code.

```c
int32_t sensor_raw_to_milli_c(uint16_t raw)
{
    int32_t v = raw & 0xFFF0u;
    if (v & 0x8000)
        v -= 0x10000;
    return v / 16 * 625 / 10;
}
```

Source: https://en.cppreference.com/w/c/language/operator_arithmetic (checked: integer division truncates toward zero since C99; undefined behavior when the quotient is not representable; signed overflow is undefined). Test values were run on GCC 14.2.

## 6. Ring buffer for samples

1. The driver keeps the last 15 samples in an array of 16 slots. The `head` and `tail` indexes mark the positions. One slot stays unused. Reading a sample pushes it at the tail. The frame builder pops from the head.
2. `sensor_sample_count` is `(tail + SIZE - head) % SIZE`. Add `SIZE` before the subtraction. This keeps the unsigned value from wrapping. With a power-of-two size, you can use a mask instead.
3. Averaging reads the samples in place from `head`. It does not remove them. Use a 64-bit sum. A large number of samples then cannot overflow the sum.
4. The average divides the sum of milli-degrees by the count. It truncates toward zero, as in section 5.
5. On a full buffer, the driver refuses new samples (`SENSOR_ERR_FULL`). The other choice is to overwrite the oldest sample. Pick one on purpose. Document it, and test it.
6. An empty buffer is a normal state and not a bug. It returns `SENSOR_ERR_EMPTY`.

Source: practice. The ring-buffer behavior was tested (`test_read_and_buffer`: 15 samples fit, the 16th gives `SENSOR_ERR_FULL` and the bus is not read).

## 7. CRC-8 and the frame format

1. The frame has 6 bytes: `AA 55 LEN MSB LSB CRC`. `AA 55` is the sync word. A receiver that lost its place searches the stream for it. `LEN` is the number of payload bytes (2). `MSB LSB` is the raw temperature in big-endian order. `CRC` is a CRC-8 over `LEN`, `MSB`, and `LSB` (3 bytes).
2. The CRC covers the length too. A damaged length is then found as a CRC error.
3. The CRC-8 used here is CRC-8/SMBUS. Its width is 8. Its polynomial is `0x07`. Its start value is 0. It has no input or output reflection, and no final exclusive OR (XOR). The catalogue lists the check value `0xF4` for the 9 ASCII characters `123456789`. Use it as the first test of every CRC code.
4. Algorithm: XOR the byte into the CRC, then do 8 steps. If the top bit is set, shift left and XOR with the polynomial. Otherwise, only shift left. Keep the result in a `uint8_t`. Cast after a shift (`(uint8_t)(crc << 1)`), because the shift promotes to `int`.
5. A CRC-8 finds all single-bit errors and all burst errors up to 8 bits. It does not stop an attacker.
6. On the wire, the format is big-endian. The high byte comes first. Build the value with shifts and masks (`(uint16_t)buf[0] << 8 | buf[1]`). Do not use a pointer cast.
7. The parser checks in this order: arguments, total length, sync bytes and length byte, and CRC. It returns different codes for a bad frame and a bad checksum. A log then shows the cause.
8. The builder consumes (pops) the sample that it packs. A test checks that the count falls by one.
9. A stream parser (not in this module) reads a byte at a time. It uses a small state machine: wait for `AA`, wait for `55`, read `LEN`, read `LEN` bytes, read the CRC, and check.

```c
uint8_t sensor_crc8(const uint8_t *data, size_t len)
{
    uint8_t crc = 0;
    for (size_t i = 0; i < len; i++) {
        crc ^= data[i];
        for (int bit = 0; bit < 8; bit++)
            crc = (crc & 0x80) ? (uint8_t)((crc << 1) ^ 0x07) : (uint8_t)(crc << 1);
    }
    return crc;
}
```

Source: https://reveng.sourceforge.io/crc-catalogue/1-15.htm (checked: CRC-8/SMBUS, width 8, poly 0x07, init 0, no reflection, xorout 0, check 0xf4). The result for the payload `02 19 00` (`0x3C`) was computed with an independent Python implementation and with the C code.

## 8. Testing with a fake device

1. The fake keeps the device state in a struct. The struct holds the WHO_AM_I value, the next raw temperature, and the step between samples. It also holds failure codes for reads and writes, a list of config writes, and a delay counter.
2. Start every test from `fake_sensor_init`. It gives a working device. Then change one field to inject one fault (`who_am_i = 0x12`, `fail_read = I2C_TIMEOUT`).
3. Check the effect on the device too. After a wrong ID, there must be no config write (`config_writes == 0`).
4. Check the order of the config writes. The reset comes first, then continuous 12-bit. Check that the driver asked for at least 2 ms of delay.
5. Test every error code at least once. Use its own scenario for each code.
6. Test the boundaries. Use buffer size minus one, full, and empty. Use frame length minus one and plus one. Change the sync byte. Change the length. Flip a data bit.
7. A fake with a step in the temperature makes each sample different. A test can then show the order of samples.
8. Use known values from an independent source. Examples are a catalogue, a calculation by hand, or a second program. Do not use values that the code under test printed.
9. Run `make asan`. It finds out-of-range indexes and undefined behavior, such as a bad shift.

Source: practice; the tests of this module use points 1 to 7.

## 9. C23 features in this module

1. `constexpr` for register addresses, bit masks, and sizes.
2. `nullptr` in tests and in checks.
3. `bool` as a keyword for `initialized`.
4. An empty initializer and designated initializers with compound literals: `*f = (fake_sensor){ .who_am_i = WHO_AM_I_VAL, ... };`.
5. `[[maybe_unused]]` in the starter code. It avoids warnings for helpers that you will use later.
6. A `typedef enum { ... } sensor_status;`. Since C23, you can write `enum sensor_status : uint8_t { ... }` to fix the size of an enum in a protocol. This module keeps the plain form. Status codes are not sent over a wire.

Source: https://en.cppreference.com/w/c/language/struct_initialization (checked: C23 `{}`). Other items compile with GCC 14.2 and `-std=c23 -Wpedantic`.

## Coming from another language

- Java: the table of function pointers is an interface. The `ctx` pointer is the `this` of an object.
- Python: the same idea is a "duck-typed" object that you pass to the driver. You can use a `Mock`.
- Go: a struct of function fields or an interface plays the same role.

## Project tasks

1. **CRC-8.** Goal: implement `sensor_crc8`. Hint: polynomial `0x07`, start value 0. Tests: the check value `0xF4` for `123456789`, the empty input, and one byte.
2. **Conversion.** Goal: implement `sensor_raw_to_milli_c` with the mask, the sign extension, and the integer math. Tests: `0x1900` is 25000, `0xE700` is -25000, `0x0010` is 62, `0xFFF0` is -62, and the two extremes.
3. **Initialization.** Goal: implement `sensor_init` as in section 4 with all error codes. Tests: success (two config writes in the right order, at least 2 ms of delay), wrong ID (no config write), NACK and timeout on read, NACK on write, and `nullptr` arguments.
4. **Read and buffer.** Goal: implement `sensor_read_temp` and `sensor_sample_count`. Tests: 15 samples fit, the 16th gives `SENSOR_ERR_FULL` and the bus is not read, bus errors are mapped, and a read before init gives `SENSOR_ERR_NOT_INIT`.
5. **Build a frame.** Goal: implement `sensor_build_frame`. Tests: the six bytes of the first frame, the CRC, the count falls by one, and the error codes for a short buffer and an empty queue.
6. **Parse a frame.** Goal: implement `sensor_parse_frame`. Tests: a good frame, a wrong sync byte, a wrong length byte, a flipped data bit (`SENSOR_ERR_CRC`), a wrong total length, and `nullptr`.
7. **Average.** Goal: implement `sensor_average_milli_c`. Tests: three samples of 25000, 26000, and 27000 give 26000. The samples stay in the buffer. An empty buffer gives `SENSOR_ERR_EMPTY`. A negative average is correct.

## Run the tests

```
cd solution && make test
```

Expected result for `solution/`: `93 passed, 0 failed`. The unchanged starter in `project/` gives `13 passed, 80 failed` and a non-zero exit code.

## Common mistakes

- Shift a `uint8_t` left and forget that the result is an `int`. Cast back to `uint8_t`.
- Convert the raw value with `(int16_t)raw >> 4` and rely on implementation-defined behavior.
- Calculate the CRC over the wrong range. For example, leave out the length byte.
- Read the bus before you check that the buffer has room.
- Return success from a failed init and leave the context half-initialized.
- Compare a CRC to a value that the same code printed. Use an independent check value.

## Going further

- Add a function `sensor_read_with_retry(ctx, attempts)`. It retries on `SENSOR_ERR_NACK` and `SENSOR_ERR_TIMEOUT`, but not on other errors. Test it with a fake that fails twice.
- Write a stream parser that finds a frame in a byte stream with noise and with a lost byte. Use a state machine, and resynchronize on `AA 55`.
- Add a configurable resolution (9 to 12 bits). Change the conversion to use the right shift for each setting.
- Replace the full-buffer rule with "overwrite the oldest sample". Update the tests.

## Verification status

Run on 2026-12-14 with GCC 14.2.0 (Debian, glibc 2.41):
- `solution/`: `make test` gave `93 passed, 0 failed`. `make asan` gave `93 passed, 0 failed`. `./sensor_demo` printed five frames, for example `AA 55 02 19 00 3C  = 25000 milli-C`.
- `project/`: `make` builds with 0 warnings. `make test` gave `13 passed, 80 failed`, exit code 2.
- CRC-8 values `0xF4` and `0x3C`: also computed with a Python 3.13 script (independent implementation).
- A real I2C bus: NOT RUN (no hardware).
- clang 19: NOT RUN for this module.

## Sources

- https://reveng.sourceforge.io/crc-catalogue/1-15.htm : CRC-8/SMBUS parameters and check value (checked).
- https://en.cppreference.com/w/c/language/operator_arithmetic : integer division and overflow rules (checked).
- https://en.cppreference.com/w/c/language/struct_initialization : designated initializers and C23 `{}` (checked).
- https://www.nxp.com/docs/en/user-guide/UM10204.pdf : I2C protocol details (NOT fetched; not checked against a source).
- https://gcc.gnu.org/onlinedocs/gcc/Warning-Options.html : `-Wswitch` and the missing-case warning in `-Wall` (NOT fetched; not checked against a source).
- Not checked against a source: I2C protocol details (UM10204 not fetched), `-Wswitch` in `-Wall`, the design-pattern names, and the sensor register map (invented for this course).

Content without a source is the author's own design.
