CC = gcc
CFLAGS = -std=c23 -Wall -Wextra -Wpedantic -g
SANITIZE = -fsanitize=address,undefined -fno-omit-frame-pointer

.PHONY: all test asan clean

all: producer consumer

producer: producer.c shmring.c shmring.h
	$(CC) $(CFLAGS) -o $@ producer.c shmring.c

consumer: consumer.c shmring.c shmring.h
	$(CC) $(CFLAGS) -o $@ consumer.c shmring.c

test_shmring: tests/test_shmring.c shmring.c shmring.h
	$(CC) $(CFLAGS) -o $@ tests/test_shmring.c shmring.c

test: test_shmring producer consumer
	./test_shmring; unit=$$?; sh tests/run.sh; script=$$?; exit $$((unit | script))

asan: clean
	$(MAKE) test CFLAGS="$(CFLAGS) $(SANITIZE)"

clean:
	rm -f producer consumer test_shmring *.o out.tmp
