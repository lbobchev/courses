.intel_syntax noprefix
.globl abs_diff, clamp_u, sum_pos, find_byte, total_price

.text
# TODO(1): long abs_diff(long a, long b). Match funcs.c. Read compiled/funcs_O2.s first.
abs_diff:
    xor eax, eax
    ret

# TODO(2): unsigned clamp_u(unsigned x, unsigned lo, unsigned hi). Use unsigned conditions.
clamp_u:
    xor eax, eax
    ret

# TODO(3): long sum_pos(const int *a, long n). Add only the positive ints, as 64-bit values.
sum_pos:
    xor eax, eax
    ret

# TODO(4): long find_byte(const unsigned char *p, unsigned char c, long n). Return the index or -1.
find_byte:
    xor eax, eax
    ret

# TODO(5): long total_price(const struct item *it, long n). The struct is 16 bytes: id at 0, qty at 4, price at 8.
total_price:
    xor eax, eax
    ret

.section .note.GNU-stack,"",@progbits
