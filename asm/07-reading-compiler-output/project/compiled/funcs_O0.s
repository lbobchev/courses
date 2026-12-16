	.file	"funcs.c"
	.intel_syntax noprefix
	.text
	.globl	abs_diff
	.type	abs_diff, @function
abs_diff:
	push	rbp
	mov	rbp, rsp
	mov	QWORD PTR [rbp-8], rdi
	mov	QWORD PTR [rbp-16], rsi
	mov	rax, QWORD PTR [rbp-8]
	cmp	rax, QWORD PTR [rbp-16]
	jle	.L2
	mov	rax, QWORD PTR [rbp-8]
	sub	rax, QWORD PTR [rbp-16]
	jmp	.L4
.L2:
	mov	rax, QWORD PTR [rbp-16]
	sub	rax, QWORD PTR [rbp-8]
.L4:
	pop	rbp
	ret
	.size	abs_diff, .-abs_diff
	.globl	clamp_u
	.type	clamp_u, @function
clamp_u:
	push	rbp
	mov	rbp, rsp
	mov	DWORD PTR [rbp-4], edi
	mov	DWORD PTR [rbp-8], esi
	mov	DWORD PTR [rbp-12], edx
	mov	eax, DWORD PTR [rbp-4]
	cmp	eax, DWORD PTR [rbp-8]
	jnb	.L6
	mov	eax, DWORD PTR [rbp-8]
	jmp	.L7
.L6:
	mov	eax, DWORD PTR [rbp-4]
	cmp	DWORD PTR [rbp-12], eax
	jnb	.L8
	mov	eax, DWORD PTR [rbp-12]
	jmp	.L7
.L8:
	mov	eax, DWORD PTR [rbp-4]
.L7:
	pop	rbp
	ret
	.size	clamp_u, .-clamp_u
	.globl	sum_pos
	.type	sum_pos, @function
sum_pos:
	push	rbp
	mov	rbp, rsp
	mov	QWORD PTR [rbp-24], rdi
	mov	QWORD PTR [rbp-32], rsi
	mov	QWORD PTR [rbp-8], 0
	mov	QWORD PTR [rbp-16], 0
	jmp	.L10
.L12:
	mov	rax, QWORD PTR [rbp-16]
	lea	rdx, [0+rax*4]
	mov	rax, QWORD PTR [rbp-24]
	add	rax, rdx
	mov	eax, DWORD PTR [rax]
	test	eax, eax
	jle	.L11
	mov	rax, QWORD PTR [rbp-16]
	lea	rdx, [0+rax*4]
	mov	rax, QWORD PTR [rbp-24]
	add	rax, rdx
	mov	eax, DWORD PTR [rax]
	cdqe
	add	QWORD PTR [rbp-8], rax
.L11:
	add	QWORD PTR [rbp-16], 1
.L10:
	mov	rax, QWORD PTR [rbp-16]
	cmp	rax, QWORD PTR [rbp-32]
	jl	.L12
	mov	rax, QWORD PTR [rbp-8]
	pop	rbp
	ret
	.size	sum_pos, .-sum_pos
	.globl	find_byte
	.type	find_byte, @function
find_byte:
	push	rbp
	mov	rbp, rsp
	mov	QWORD PTR [rbp-24], rdi
	mov	eax, esi
	mov	QWORD PTR [rbp-40], rdx
	mov	BYTE PTR [rbp-28], al
	mov	QWORD PTR [rbp-8], 0
	jmp	.L15
.L18:
	mov	rdx, QWORD PTR [rbp-8]
	mov	rax, QWORD PTR [rbp-24]
	add	rax, rdx
	movzx	eax, BYTE PTR [rax]
	cmp	BYTE PTR [rbp-28], al
	jne	.L16
	mov	rax, QWORD PTR [rbp-8]
	jmp	.L17
.L16:
	add	QWORD PTR [rbp-8], 1
.L15:
	mov	rax, QWORD PTR [rbp-8]
	cmp	rax, QWORD PTR [rbp-40]
	jl	.L18
	mov	rax, -1
.L17:
	pop	rbp
	ret
	.size	find_byte, .-find_byte
	.globl	total_price
	.type	total_price, @function
total_price:
	push	rbp
	mov	rbp, rsp
	mov	QWORD PTR [rbp-24], rdi
	mov	QWORD PTR [rbp-32], rsi
	mov	QWORD PTR [rbp-8], 0
	mov	QWORD PTR [rbp-16], 0
	jmp	.L20
.L21:
	mov	rax, QWORD PTR [rbp-16]
	sal	rax, 4
	mov	rdx, rax
	mov	rax, QWORD PTR [rbp-24]
	add	rax, rdx
	mov	eax, DWORD PTR [rax+4]
	movsx	rdx, eax
	mov	rax, QWORD PTR [rbp-16]
	sal	rax, 4
	mov	rcx, rax
	mov	rax, QWORD PTR [rbp-24]
	add	rax, rcx
	mov	rax, QWORD PTR [rax+8]
	imul	rax, rdx
	add	QWORD PTR [rbp-8], rax
	add	QWORD PTR [rbp-16], 1
.L20:
	mov	rax, QWORD PTR [rbp-16]
	cmp	rax, QWORD PTR [rbp-32]
	jl	.L21
	mov	rax, QWORD PTR [rbp-8]
	pop	rbp
	ret
	.size	total_price, .-total_price
	.globl	mul10p3
	.type	mul10p3, @function
mul10p3:
	push	rbp
	mov	rbp, rsp
	mov	QWORD PTR [rbp-8], rdi
	mov	rdx, QWORD PTR [rbp-8]
	mov	rax, rdx
	sal	rax, 2
	add	rax, rdx
	add	rax, rax
	add	rax, 3
	pop	rbp
	ret
	.size	mul10p3, .-mul10p3
	.globl	call_twice
	.type	call_twice, @function
call_twice:
	push	rbp
	mov	rbp, rsp
	sub	rsp, 16
	mov	QWORD PTR [rbp-8], rdi
	mov	QWORD PTR [rbp-16], rsi
	mov	rax, QWORD PTR [rbp-16]
	mov	rdx, QWORD PTR [rbp-8]
	mov	rdi, rax
	call	rdx
	mov	rdx, rax
	mov	rax, QWORD PTR [rbp-8]
	mov	rdi, rdx
	call	rax
	leave
	ret
	.size	call_twice, .-call_twice
	.section	.note.GNU-stack,"",@progbits
