#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

int LLVMFuzzerTestOneInput(const uint8_t *data, size_t size);

static uint64_t state = UINT64_C(0x9E3779B97F4A7C15);

static uint64_t next(void)
{
    state ^= state << 13;
    state ^= state >> 7;
    state ^= state << 17;
    return state;
}

int main(int argc, char **argv)
{
    size_t runs = 0;
    for (int i = 1; i < argc; i++) {
        FILE *f = fopen(argv[i], "rb");
        if (f == nullptr) {
            continue;
        }
        uint8_t buf[256];
        size_t n = fread(buf, 1, sizeof buf, f);
        fclose(f);
        LLVMFuzzerTestOneInput(buf, n);
        runs++;
    }
    static const char alphabet[] = "ch=,val-0123456789 \n\t";
    for (size_t r = 0; r < 100000; r++) {
        uint8_t buf[40];
        size_t n = (size_t)(next() % sizeof buf);
        for (size_t k = 0; k < n; k++) {
            buf[k] = (uint8_t)alphabet[next() % (sizeof alphabet - 1)];
        }
        LLVMFuzzerTestOneInput(buf, n);
        runs++;
    }
    printf("fuzz smoke: %zu inputs, no crash\n", runs);
    return 0;
}
