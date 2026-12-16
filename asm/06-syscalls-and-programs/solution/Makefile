all: mycat

mycat: mycat.o
	ld -o $@ $<

mycat.o: mycat.s
	as -o $@ $<

test: all
	sh tests/run.sh

clean:
	rm -f mycat *.o

.PHONY: all test clean
