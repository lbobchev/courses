.text
.globl sum_array, max_i64, fib_iter, my_strlen

// x0 = pointer to int64 array, x1 = count; returns the sum in x0
sum_array:
    mov x2, xzr
    mov x3, xzr
.Lsum_loop:
    cmp x3, x1
    b.hs .Lsum_done
    ldr x4, [x0, x3, lsl #3]
    add x2, x2, x4
    add x3, x3, #1
    b .Lsum_loop
.Lsum_done:
    mov x0, x2
    ret

// returns the largest value, or INT64_MIN when the count is 0
max_i64:
    movz x2, #0x8000, lsl #48
    mov x3, xzr
.Lmax_loop:
    cmp x3, x1
    b.hs .Lmax_done
    ldr x4, [x0, x3, lsl #3]
    cmp x4, x2
    csel x2, x4, x2, gt
    add x3, x3, #1
    b .Lmax_loop
.Lmax_done:
    mov x0, x2
    ret

// x0 = n; returns fib(n)
fib_iter:
    mov x1, xzr
    mov x2, #1
.Lfib_loop:
    cbz x0, .Lfib_done
    add x3, x1, x2
    mov x1, x2
    mov x2, x3
    sub x0, x0, #1
    b .Lfib_loop
.Lfib_done:
    mov x0, x1
    ret

// x0 = zero-terminated string; returns the length
my_strlen:
    mov x1, xzr
.Llen_loop:
    ldrb w2, [x0, x1]
    cbz w2, .Llen_done
    add x1, x1, #1
    b .Llen_loop
.Llen_done:
    mov x0, x1
    ret
