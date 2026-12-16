.text
.globl sum_array, max_i64, fib_iter, my_strlen

# a0 = pointer to int64 array, a1 = count; returns the sum in a0
sum_array:
    li t0, 0
    li t1, 0
1:
    bgeu t1, a1, 2f
    slli t2, t1, 3
    add t2, a0, t2
    ld t3, 0(t2)
    add t0, t0, t3
    addi t1, t1, 1
    j 1b
2:
    mv a0, t0
    ret

# returns the largest value, or INT64_MIN when the count is 0
max_i64:
    li t0, 1
    slli t0, t0, 63
    li t1, 0
1:
    bgeu t1, a1, 3f
    slli t2, t1, 3
    add t2, a0, t2
    ld t3, 0(t2)
    ble t3, t0, 2f
    mv t0, t3
2:
    addi t1, t1, 1
    j 1b
3:
    mv a0, t0
    ret

# a0 = n; returns fib(n)
fib_iter:
    li t0, 0
    li t1, 1
1:
    beqz a0, 2f
    add t2, t0, t1
    mv t0, t1
    mv t1, t2
    addi a0, a0, -1
    j 1b
2:
    mv a0, t0
    ret

# a0 = zero-terminated string; returns the length
my_strlen:
    li t0, 0
1:
    add t1, a0, t0
    lbu t2, 0(t1)
    beqz t2, 2f
    addi t0, t0, 1
    j 1b
2:
    mv a0, t0
    ret
