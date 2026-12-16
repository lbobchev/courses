# Questions

Answer each question in one or two sentences on the line of its label.
Look at the files in `compiled/` to find the answers.

Q1. In `compiled/funcs_O2.s`, how does `abs_diff` pick the result without a branch? Name the instruction.
A1:

Q2. In `compiled/funcs_O2.s`, which instruction does the work of `x * 10` in `mul10p3`?
A2:

Q3. In `compiled/funcs_O0.s`, which register is the frame pointer, and which two instructions start every function?
A3:

Q4. In `total_price` at -O2, by how many bytes does the loop advance in each step, and which field of the struct is at offset 8?
A4:

Q5. In `call_twice` at -O2, what is the name of the optimization that turns the second call into `jmp rax`?
A5:

Q6. In `sum_pos` at -O2, does the loop compare an index with `n`, or a pointer with an end value? Use the word that names it.
A6:

Q7. In `compiled/funcs_O0.s`, where do the arguments of `abs_diff` live while the function runs?
A7:

Q8. Why does `call_twice` at -O2 push `rbx` and pop it later? Use the name of the register class.
A8:

Q9. Why does `clamp_u` use `cmovbe` and `cmovnb` and not `cmovle` and `cmovge`?
A9:
