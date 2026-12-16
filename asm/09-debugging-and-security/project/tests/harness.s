.intel_syntax noprefix
.globl probe, probe_misaligned, probe_calls

.text
probe:
    lea rax, [rsp + 8]
    test al, 15
    jz .Lp_aligned
    mov dword ptr [rip + probe_misaligned], 1
.Lp_aligned:
    inc dword ptr [rip + probe_calls]
    ret

.data
probe_misaligned: .long 0
probe_calls: .long 0

.section .note.GNU-stack,"",@progbits
