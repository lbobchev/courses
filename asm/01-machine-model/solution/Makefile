PROGS = ex1 ex2 ex3

all: $(PROGS)

$(PROGS): %: %.o
	ld -o $@ $<

%.o: %.s
	as -o $@ $<

test: all
	sh tests/run.sh

clean:
	rm -f $(PROGS) *.o

.PHONY: all test clean
