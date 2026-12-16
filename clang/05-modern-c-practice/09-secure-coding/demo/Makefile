CC ?= cc

.PHONY: show clean

show:
	@$(CC) -std=c23 -O2 -S -o - dead_store.c > dead_store.s; \
	echo "stores of zero bytes in with_memset:"; \
	awk '/^with_memset:/,/\.size\twith_memset/' dead_store.s | grep -cE 'movq\s+\$$0|movb\s+\$$0|rep stos|call\s+memset' || true; \
	echo "stores of zero bytes in with_volatile_wipe:"; \
	awk '/^with_volatile_wipe:/,/\.size\twith_volatile_wipe/' dead_store.s | grep -cE 'movb\s+\$$0|movq\s+\$$0|rep stos|call\s+memset' || true

clean:
	rm -f dead_store.s
