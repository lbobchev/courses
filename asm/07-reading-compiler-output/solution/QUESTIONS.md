# Questions

Answer each question in one or two sentences on the line of its label.
Look at the files in `compiled/` to find the answers.

Q1. In `compiled/funcs_O2.s`, how does `abs_diff` pick the result without a branch? Name the instruction.
A1: It computes both a-b and b-a, then a conditional move (`cmovg`) keeps the right one after `cmp`.

Q2. In `compiled/funcs_O2.s`, which instruction does the work of `x * 10` in `mul10p3`?
A2: Two `lea` instructions: the first computes x*5, and the second computes x*5*2+3. No `imul` is needed.

Q3. In `compiled/funcs_O0.s`, which register is the frame pointer, and which two instructions start every function?
A3: The register is `rbp`. The function starts with `push rbp` and `mov rbp, rsp`.

Q4. In `total_price` at -O2, by how many bytes does the loop advance in each step, and which field of the struct is at offset 8?
A4: The pointer advances 16 bytes, the size of the struct. The `price` field is at offset 8.

Q5. In `call_twice` at -O2, what is the name of the optimization that turns the second call into `jmp rax`?
A5: It is a tail call. The result of the second call is the result of the function, so a jump replaces call and ret.

Q6. In `sum_pos` at -O2, does the loop compare an index with `n`, or a pointer with an end value? Use the word that names it.
A6: It compares a pointer (`rdi`) with an end pointer (`rsi`). The compiler computed the end address before the loop.

Q7. In `compiled/funcs_O0.s`, where do the arguments of `abs_diff` live while the function runs?
A7: At -O0 the function copies them from the registers to the stack, in slots below `rbp`.

Q8. Why does `call_twice` at -O2 push `rbx` and pop it later? Use the name of the register class.
A8: `rbx` is a callee-saved register. The function must restore the value that the caller had in it. The saved copy lives on the stack.

Q9. Why does `clamp_u` use `cmovbe` and `cmovnb` and not `cmovle` and `cmovge`?
A9: The type is unsigned. Unsigned comparisons use the below/above conditions (CF). Signed comparisons use less/greater (SF and OF).
