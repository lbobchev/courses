	.file	"funcs.c"
	.intel_syntax noprefix
	.text
	.p2align 4
	.globl	abs_diff
	.type	abs_diff, @function
abs_diff:
	mov	rdx, rdi
	mov	rax, rsi
	sub	rdx, rsi
	sub	rax, rdi
	cmp	rdi, rsi
	cmovg	rax, rdx
	ret
	.size	abs_diff, .-abs_diff
	.p2align 4
	.globl	clamp_u
	.type	clamp_u, @function
clamp_u:
	cmp	edi, edx
	mov	eax, esi
	cmovbe	edx, edi
	cmp	edi, esi
	cmovnb	eax, edx
	ret
	.size	clamp_u, .-clamp_u
	.p2align 4
	.globl	sum_pos
	.type	sum_pos, @function
sum_pos:
	test	rsi, rsi
	jle	.L12
	lea	rsi, [rdi+rsi*4]
	xor	edx, edx
	.p2align 5
	.p2align 4
	.p2align 3
.L11:
	movsx	rax, DWORD PTR [rdi]
	mov	rcx, rax
	add	rax, rdx
	test	ecx, ecx
	cmovg	rdx, rax
	add	rdi, 4
	cmp	rsi, rdi
	jne	.L11
	mov	rax, rdx
	ret
	.p2align 4,,10
	.p2align 3
.L12:
	xor	edx, edx
	mov	rax, rdx
	ret
	.size	sum_pos, .-sum_pos
	.p2align 4
	.globl	find_byte
	.type	find_byte, @function
find_byte:
	test	rdx, rdx
	jle	.L17
	xor	eax, eax
	jmp	.L16
	.p2align 4
	.p2align 4,,10
	.p2align 3
.L19:
	add	rax, 1
	cmp	rdx, rax
	je	.L17
.L16:
	cmp	BYTE PTR [rdi+rax], sil
	jne	.L19
	ret
	.p2align 4,,10
	.p2align 3
.L17:
	mov	rax, -1
	ret
	.size	find_byte, .-find_byte
	.p2align 4
	.globl	total_price
	.type	total_price, @function
total_price:
	test	rsi, rsi
	jle	.L23
	sal	rsi, 4
	xor	edx, edx
	lea	rcx, [rdi+rsi]
	.p2align 5
	.p2align 4
	.p2align 3
.L22:
	movsx	rax, DWORD PTR [rdi+4]
	imul	rax, QWORD PTR [rdi+8]
	add	rdi, 16
	add	rdx, rax
	cmp	rcx, rdi
	jne	.L22
	mov	rax, rdx
	ret
	.p2align 4,,10
	.p2align 3
.L23:
	xor	edx, edx
	mov	rax, rdx
	ret
	.size	total_price, .-total_price
	.p2align 4
	.globl	mul10p3
	.type	mul10p3, @function
mul10p3:
	lea	rax, [rdi+rdi*4]
	lea	rax, [rax+3+rax]
	ret
	.size	mul10p3, .-mul10p3
	.p2align 4
	.globl	call_twice
	.type	call_twice, @function
call_twice:
	push	rbx
	mov	rbx, rdi
	mov	rdi, rsi
	call	rbx
	mov	rdi, rax
	mov	rax, rbx
	pop	rbx
	jmp	rax
	.size	call_twice, .-call_twice
	.section	.note.GNU-stack,"",@progbits
