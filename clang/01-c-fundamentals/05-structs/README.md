# Structs, Memory Layout and Binary Formats in C

> **Level:** Intermediate · **Time:** 6-8 hours · **Tested with:** ISO C23; GCC 14.2.0 and Clang 19.1.7 (`-std=c23`), glibc 2.41, x86-64 Linux

## Before you start

- You can use pointers and arrays in C and compile with `gcc -std=c23 -Wall -Wextra -Wpedantic`.
- You can write and use a function that takes a pointer and a length.
- You can use shifts and masks on integers (`>>`, `<<`, `&`, `|`). Recap: `x >> 8` moves the bits right by 8. `x & 0x0F` keeps the low 4 bits. `(x << 8) | y` puts `x` in the high byte of a 16-bit number.
- You know that a byte is 8 bits and that two hex digits are one byte.


## What you will build
You build a parser for a network packet: an Ethernet frame that holds an IPv4 header. You write functions that read big-endian numbers from bytes, fill C structs, print MAC and IP addresses, and compute the IPv4 header checksum. You also study how the compiler lays out a struct in memory and why you should not cast a byte buffer to a struct pointer.


## What you will learn
- Define, initialize, copy and pass structs, and use designated initializers.
- Predict the size and field offsets of a struct, and prove them with `offsetof` and `static_assert`.
- Reorder fields to reduce padding.
- Explain byte order (endianness) and write portable big-endian read and write functions.
- Parse a binary format safely with length checks and no pointer casts.
- Choose between struct overlay, `memcpy`, and field-by-field parsing, and explain the risks.
- Use enums, unions and bit-fields, and state what is implementation-defined.


### Setup
You need GCC 13 or newer (or Clang 18) and GNU Make.
```bash
cd project            # or: cd solution
make                  # builds ./demo
make test             # builds and runs tests/test_packet.c
make asan             # tests with AddressSanitizer + UBSan
make clean
```



## 1. Declaring and using structs
- A struct groups named fields of different types in one object.
```c
struct point {
    int x;
    int y;
};

struct point p = {10, 20};            /* positional initializer */
struct point q = {.y = 5, .x = 1};    /* designated initializer: order is free */
struct point z = {};                  /* C23: all fields zero */
p.x = 3;
struct point *pp = &p;
pp->y = 4;                            /* same as (*pp).y = 4 */
```
- Fields you do not name in an initializer are set to zero (as for a static object).
- `typedef` gives a short name: `typedef struct point point;`, or in one step:
```c
typedef struct {
    uint8_t dest[6];
    uint8_t src[6];
    uint16_t ethertype;
} eth_header;
```
- A struct has a tag (`struct point`) and an optional typedef name. A struct that refers to itself (a list node) needs the tag: `struct node { struct node *next; };`.
- A struct can be copied with `=`, passed by value, and returned by value. This copies every byte (also arrays inside it). For a big struct pass a `const struct x *`.
- Compound literals make a temporary struct in an expression: `draw((struct point){.x = 1, .y = 2});`. Their lifetime is the enclosing block. `*out = (options){.repeat = 1};` replaces a whole struct.
- You cannot compare structs with `==`. Compare field by field. `memcmp` on a struct is wrong because of padding bytes (section 3).
- Structs can nest. An array of structs is a contiguous block. An anonymous struct or union inside a struct (C11) lets you write `s.field` without an inner name.
- Source: https://en.cppreference.com/w/c/language/struct and https://en.cppreference.com/w/c/language/struct_initialization


## 2. Size and alignment
- Every type has a size (`sizeof`) and an alignment (`alignof`, a keyword in C23). An object of a type must sit at an address that is a multiple of its alignment.
- On x86-64 Linux (the System V ABI): `char` 1/1, `short` 2/2, `int` 4/4, `long` 8/8, pointer 8/8, `float` 4/4, `double` 8/8 (size/alignment). Other platforms differ.
- `<stdalign.h>` is not needed in C23: `alignof(T)` and `alignas(N)` are keywords.
- `max_align_t` is a type with the strongest fundamental alignment. `malloc` returns memory aligned for it.
- Source: https://en.cppreference.com/w/c/language/object (alignment) and https://en.cppreference.com/w/c/language/_Alignas


## 3. Padding
The compiler puts each field at an offset that is a multiple of its alignment. It adds unused padding bytes. It also pads the end so that an array of the struct keeps every element aligned.
```c
struct padded_example {
    char c;     /* offset 0 */
    int i;      /* offset 4 (3 bytes of padding before it) */
    short s;    /* offset 8 */
};              /* sizeof is 12: 2 bytes of tail padding */

struct reordered_example {
    int i;      /* offset 0 */
    short s;    /* offset 4 */
    char c;     /* offset 6 */
};              /* sizeof is 8 */
```
- Rule of thumb: order fields from the largest alignment to the smallest to reduce padding.
- The standard guarantees that fields are in declaration order and that the first field is at offset 0. It does not give the amount of padding.
- `offsetof(type, member)` (in `<stddef.h>`) gives the byte offset.
- Prove your assumption at compile time. `static_assert` with no message is valid in C23:
```c
static_assert(sizeof(struct padded_example) == 12);
static_assert(offsetof(struct padded_example, i) == 4);
```
  If the platform differs, the build fails at once with a clear line. This is how you protect code that depends on a layout.
- Padding bytes have indeterminate values. Do not send a raw struct over a network or write it to a file as a format. Another compiler or CPU can lay it out differently. Also the padding can leak old stack data (a security problem).
- Tools: `pahole -C name binary` (from the `dwarves` package) prints holes and sizes. `-Wpadded` warns about padding (noisy).
- Source: https://en.cppreference.com/w/c/types/offsetof


## 4. Enums
- An enum is an integer type with named constants.
```c
typedef enum {
    PARSE_OK,
    PARSE_TOO_SHORT,
    PARSE_BAD_VERSION,
    PARSE_BAD_IHL,
} parse_status;
```
- Constants start at 0 and go up by 1, unless you set a value.
- Before C23 the constants had type `int` and the enum type was implementation-defined (a compatible integer type). C23 lets you fix the underlying type: `typedef enum : uint8_t { A, B } small_enum;` or `enum : int {...}` as in `packet.h`. The type is then known, and the values must fit.
- C23 also allows enum constants wider than `int` when you fix the underlying type.
- A `switch` over an enum with no `default` lets the compiler warn (`-Wswitch`) when you forget a value. Prefer this to `default`.
- Source: https://en.cppreference.com/w/c/language/enum


## 5. Unions and tagged unions
- A union stores one of its members at a time. All members share the same bytes. `sizeof` is the largest member (plus padding).
```c
typedef struct {
    enum : uint8_t { VALUE_INT, VALUE_DOUBLE } kind;
    union {
        long i;
        double d;
    };
} value;
```
- A "tagged union" keeps a `kind` field that says which member is valid. Check it before you read.
- Reading a union member other than the last one written is allowed in C: the bytes are reinterpreted (type punning). In C++ it is not. If the representation is invalid for the new type (a trap representation), the behavior is undefined.
- Use `memcpy` between objects of different types when you do not need a union.
- Source: https://en.cppreference.com/w/c/language/union


## 6. Bit-fields
```c
struct flags {
    unsigned ready : 1;
    unsigned error : 1;
    unsigned mode  : 2;
    unsigned id    : 4;
};
```
- A bit-field takes a given number of bits. It saves memory for flags.
- What is implementation-defined: the allocation order of the bits (low to high or high to low), whether a field may cross a storage unit, the alignment, and whether a plain `int` field is signed. Bit-fields cannot be addressed (`&s.ready` is an error).
- Because of this, never use a bit-field to match a wire format or a hardware register in portable code. Use masks and shifts. `parse_ipv4` reads the 3-bit flags and 13-bit fragment offset with `>> 13` and `& 0x1FFF`.
- C23 adds `_BitInt(N)` (a type with exactly N bits) and allows bit-fields of `_BitInt`.
- Source: https://en.cppreference.com/w/c/language/bit_field


## 7. Byte order (endianness)
- A number of more than one byte can be stored with the most significant byte first (big-endian) or last (little-endian).
- x86-64 and most ARM systems in Linux are little-endian. Network protocols (IP, TCP, UDP, Ethernet fields) use big-endian ("network byte order").
- The 32-bit number `0x12345678` is stored as `12 34 56 78` (big) or `78 56 34 12` (little).
- C23 gives compile-time constants in `<stdbit.h>`: `__STDC_ENDIAN_LITTLE__`, `__STDC_ENDIAN_BIG__` and `__STDC_ENDIAN_NATIVE__`. You can write `static_assert(__STDC_ENDIAN_NATIVE__ == __STDC_ENDIAN_LITTLE__);`. (glibc 2.41 provides them: checked by compile.)
- POSIX gives `htons`, `htonl`, `ntohs`, `ntohl` in `<arpa/inet.h>`. They are fine for network programs. They work only when the value is already in an aligned object of the right width.
- A portable way that does not depend on the CPU is to read each byte and shift:
```c
uint16_t read_be16(const uint8_t *p)
{
    return (uint16_t)((p[0] << 8) | p[1]);
}

uint32_t read_be32(const uint8_t *p)
{
    return ((uint32_t)p[0] << 24) | ((uint32_t)p[1] << 16)
         | ((uint32_t)p[2] << 8)  |  (uint32_t)p[3];
}
```
  Cast each byte to `uint32_t` before you shift by 24. Otherwise `p[0] << 24` is done in `int`, and a value of 128 or more shifts into the sign bit, which is undefined for signed `int`. (This is why the cast is there.)
- Compilers turn such code into a single load plus a byte swap. There is no speed reason to cast pointers.
- The write function is the mirror: `p[0] = (uint8_t)(value >> 24);` and so on.
- `__builtin_bswap16/32/64` (GCC, Clang) swap bytes. C23 has no standard byte swap function.
- Source: https://en.cppreference.com/w/c/numeric/bit (stdbit, not fetched), https://man7.org/linux/man-pages/man3/htonl.3.html (not fetched)


## 8. Why not to overlay a struct on a byte buffer
Many old programs do this:
```c
struct eth *eth = (struct eth *)raw;   /* BAD */
```
It has four problems.
1. Alignment: `raw` may not be aligned for the struct. A misaligned access is undefined and traps on some CPUs.
2. Strict aliasing: reading a `uint8_t` array through a `struct` lvalue breaks the rule about which types can access an object. The compiler may reorder or delete the access.
3. Padding: the struct layout may not match the wire layout. `__attribute__((packed))` removes padding in GCC and Clang (also `[[gnu::packed]]`), but it is not standard C, and members of a packed struct are not aligned. Taking the address of such a member can give a misaligned pointer (GCC warns with `-Waddress-of-packed-member`).
4. Endianness: multi-byte fields still have the wire byte order.
Good alternatives, from best to worst:
- Parse field by field with explicit reads (`read_be16`), as in this module. Clear and portable.
- Copy bytes into a struct with `memcpy(&hdr, raw, sizeof hdr)`. It is safe for alignment and aliasing, but needs a packed or exactly laid out struct and then a byte swap of each field.
- Overlay with a packed struct. Only when you control the platform and test it.
- In this module `eth_header` and `ipv4_header` are normal structs in host form. The parser fills them from bytes. No packed attribute is needed. This is the safest design.
- Source: https://en.cppreference.com/w/c/language/object (effective type rules, "strict aliasing") and https://gcc.gnu.org/onlinedocs/gcc/Common-Type-Attributes.html (`packed`, not fetched)


## 9. Parsing with checks
Rules for a binary parser:
1. Take a pointer and a length. Never read a byte before you checked the length.
2. Check the length first, the version next, then derived fields. The order of the checks in `parse_ipv4` is: too short (len < 20), wrong version (high nibble of byte 0 is not 4), wrong header length (IHL < 5 or IHL * 4 > len).
3. Compute sizes without overflow. `(size_t)ihl * 4` cannot overflow for a 4-bit field. For a 32-bit length field use `<stdckdint.h>`.
4. Return a status, not a boolean. A status enum with `[[nodiscard]]` forces the caller to look at it.
5. Never trust a length field from the packet to read more than the buffer holds.
6. Do not modify the input. Take `const uint8_t *`.
7. Test with short buffers (length 0, one less than the minimum).
```c
parse_status parse_ipv4(const uint8_t *data, size_t len, ipv4_header *out)
{
    if (len < IPV4_MIN_HEADER_SIZE) {
        return PARSE_TOO_SHORT;
    }
    uint8_t version = data[0] >> 4;
    uint8_t ihl = data[0] & 0x0F;
    if (version != 4) {
        return PARSE_BAD_VERSION;
    }
    if (ihl < 5 || (size_t)ihl * 4 > len) {
        return PARSE_BAD_IHL;
    }
    /* ... fill *out ... */
    return PARSE_OK;
}
```
- Use `uint8_t` (from `<stdint.h>`) for bytes you parse. Use `memcpy` for fixed byte arrays such as MAC and IP addresses.
- A function parameter written `const uint8_t mac[static 6]` tells the compiler that the caller passes at least 6 elements, and GCC and Clang can warn about a smaller array.


## 10. The packet formats used here
- Ethernet II frame header: 6 bytes destination MAC, 6 bytes source MAC, 2 bytes EtherType (big-endian). `0x0800` means IPv4, `0x86DD` IPv6, `0x0806` ARP. The header is 14 bytes.
- IPv4 header (RFC 791), at least 20 bytes:

| Bytes | Field |
|-------|-------|
| 0 | version (high 4 bits), IHL = header length in 32-bit words (low 4 bits) |
| 1 | DSCP (high 6 bits), ECN (low 2 bits) |
| 2-3 | total length |
| 4-5 | identification |
| 6-7 | flags (high 3 bits), fragment offset (low 13 bits) |
| 8 | time to live (TTL) |
| 9 | protocol (6 = TCP, 17 = UDP, 1 = ICMP) |
| 10-11 | header checksum |
| 12-15 | source address |
| 16-19 | destination address |
- If IHL is greater than 5, options follow the 20 bytes. The header is `IHL * 4` bytes long.
- Print a MAC as six lower case hex pairs with colons. Print an IPv4 address as four decimals with dots.
- Source: https://www.rfc-editor.org/rfc/rfc791 (not fetched) and https://standards.ieee.org/ (Ethernet II; not fetched)


## 11. The Internet checksum (RFC 1071)
- Add all 16-bit big-endian words of the header (with the checksum field set to 0 to compute, or as is to verify). Keep the sum in 32 bits. Fold the carries: while the sum has bits above bit 15, add the high half to the low half. Take the bitwise complement.
- If a header has a correct checksum field, the same calculation over the whole header returns 0.
- An odd last byte is padded with a zero byte on the right (it is the high byte of the last word).
```c
uint16_t ipv4_checksum(const uint8_t *header, size_t len)
{
    uint32_t sum = 0;
    size_t i = 0;
    for (; i + 1 < len; i += 2) {
        sum += read_be16(header + i);
    }
    if (i < len) {
        sum += (uint32_t)header[i] << 8;
    }
    while ((sum >> 16) != 0) {
        sum = (sum & 0xFFFF) + (sum >> 16);
    }
    return (uint16_t)~sum;
}
```
- The test packet has the checksum `0x0B9B` (calculated with a separate script).
- `~sum` is done in `int` after the promotion of the `uint32_t`. It is already 32 bits, so the cast to `uint16_t` keeps the low 16 bits. Write the cast.
- Source: https://www.rfc-editor.org/rfc/rfc1071 (not fetched)


## 12. Flexible array members and opaque structs
- A struct can end with an array of unknown length: `struct buffer { size_t length; char data[]; };`. Allocate `sizeof(struct buffer) + n`. `sizeof` does not include `data`.
- An opaque struct is declared in a header and defined in the `.c` file: `typedef struct stack stack;`. Callers can only hold `stack *`. This hides the layout and lets you change it without breaking callers.
- Source: https://en.cppreference.com/w/c/language/struct (flexible array member)


## 13. Useful idioms
- Number of elements of an array of structs: `sizeof table / sizeof table[0]`.
- `container_of`-style: given a pointer to a member, compute the pointer to the struct with `offsetof`. Used in the Linux kernel. Use with care.
- A struct that holds an array can be passed by value to return an array. Prefer a pointer for big arrays.
- Zero a struct before you fill part of it, if the struct is copied to the outside: `eth_header h = {};` (C23) or `memset`.
- Do not use `memcmp` or `memcpy`-to-file on structs with padding when the result must be stable.


## Coming from another language
- Java: a struct or class has methods and hidden layout. A C struct is only data. You see the layout, and padding is part of it.
- Python: `struct.unpack(">HH", data)` parses big-endian fields. In C you write the reads yourself.
- Go, Rust: packed and endian-aware reads exist in the library (`binary.BigEndian`, `u16::from_be_bytes`). The C functions in this module do the same.


## Project tasks
1. Byte order functions (`TODO(1)`): `read_be16`, `read_be32`, `write_be16`, `write_be32`. Hints: shifts and OR; cast bytes to `uint32_t` first. Tests: known values, values with the high bit set, a write followed by a read.
2. `parse_eth` (`TODO(2)`). Fill the Ethernet header; return `PARSE_TOO_SHORT` below 14 bytes. Hint: `memcpy` for the two addresses. Tests: the sample frame, a 13-byte input, and length 0.
3. `parse_ipv4` (`TODO(3)`). Fill the IPv4 header with the three checks in order. Hints: split the first byte into nibbles; split byte 1 into 6 and 2 bits; split bytes 6-7 into 3 and 13 bits. Tests: the sample header, each error, a header with options (IHL 6), a header with other flag and fragment values.
4. `format_mac` and `format_ip` (`TODO(4)`). Print with `snprintf`; return its result. Tests: exact text, length, and a buffer that is too small.
5. `ipv4_checksum` (`TODO(5)`). Implement RFC 1071. Tests: a valid header gives 0; a header with the checksum field zeroed gives `0x0B9B`; an odd length; a carry case.
6. Layout study (no TODO). Read the `static_assert` lines in `tests/test_packet.c`. Change `padded_example` and watch the build fail. Run `pahole` if you have it.


## Run the tests
```bash
cd solution
make test      # expect: 51 passed, 0 failed
make asan      # expect: 51 passed, 0 failed
./demo         # prints the decoded sample packet and "checksum:  ok"
```
In `project/` the tests fail until you finish the tasks (`7 passed, 44 failed`).


## Common mistakes
- You cast a byte buffer to a struct pointer and read fields. It can break on alignment, aliasing and byte order.
- You write `p[0] << 24` without a cast to `uint32_t`.
- You use `sizeof(struct)` as the wire size. Padding makes it too big.
- You forget the byte order of multi-byte fields and print `0x0008` for `0x0800`.
- You read `ihl * 4` bytes without checking the buffer length.
- You compare two structs with `memcmp`.
- You use a bit-field for a wire format.


## Going further
- Parse a UDP header (8 bytes) after IPv4 and verify its length against the IP total length.
- Write `eth_write(uint8_t *out, size_t size, const eth_header *h)` and test that parse(write(x)) equals x.
- Add VLAN support (EtherType `0x8100`, 4 more bytes) and test it.
- Write a function that prints the layout of any struct with `offsetof` for a list of fields, and use it to compare two field orders.


## Verification status
Run on 2026-12-14 with GCC 14.2.0 (Debian, glibc 2.41, x86-64):
- `cd solution && make test`: `51 passed, 0 failed`; no warnings with `-std=c23 -Wall -Wextra -Wpedantic`.
- `cd solution && make asan`: `51 passed, 0 failed`; no sanitizer report.
- `cd solution && ./demo`: prints the Ethernet and IPv4 fields and `checksum:  ok`.
- `cd project && make test`: builds; tests fail as designed (`7 passed, 44 failed`).
- `diff -r solution/tests project/tests`: identical.
- Checked: the sample checksum 0x0B9B with a separate Python calculation; `__STDC_ENDIAN_NATIVE__` with a compile test on glibc 2.41.
- NOT RUN: Clang build, Valgrind, big-endian platform, `pahole`.
- NOT CHECKED against a source: RFC 791 and RFC 1071 text (the algorithm was checked by running it), the claims about `-Waddress-of-packed-member` and `[[gnu::packed]]`, and the C23 rule for enum constants wider than `int`.


## Sources
Checked in this session:
- The local header `/usr/include/stdbit.h` (glibc 2.41): `__STDC_ENDIAN_*` macros exist.
- https://en.cppreference.com/w/c/23 (fetched earlier in this work): C23 `static_assert` without message, empty initializer, `constexpr`, fixed enum underlying type.
- https://gcc.gnu.org/projects/c-status.html: GCC 13 supports fixed enum underlying types and `constexpr`.
Listed, not fetched:
- https://en.cppreference.com/w/c/language/struct
- https://en.cppreference.com/w/c/language/struct_initialization
- https://en.cppreference.com/w/c/language/enum
- https://en.cppreference.com/w/c/language/union
- https://en.cppreference.com/w/c/language/bit_field
- https://en.cppreference.com/w/c/language/object
- https://en.cppreference.com/w/c/types/offsetof
- https://en.cppreference.com/w/c/numeric/bit
- https://www.rfc-editor.org/rfc/rfc791
- https://www.rfc-editor.org/rfc/rfc1071
- https://man7.org/linux/man-pages/man3/htonl.3.html
- https://gcc.gnu.org/onlinedocs/gcc/Common-Type-Attributes.html
My own design: the API, the parser check order, the test data.

Content without a source is the author's own design.
