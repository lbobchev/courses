#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

int has_avx2(void);
size_t find_byte_sse2(const uint8_t *p, size_t n, int c);
void add_i32_sse2(int32_t *dst, const int32_t *a, const int32_t *b, size_t n);
void add_i32_avx2(int32_t *dst, const int32_t *a, const int32_t *b, size_t n);
void add_i32_scalar(int32_t *dst, const int32_t *a, const int32_t *b, size_t n);
void add_i32(int32_t *dst, const int32_t *a, const int32_t *b, size_t n);
extern int simd_force_off;

static int passed, failed;
#define CHECK(c)                                                        \
    do {                                                                \
        if (c) passed++;                                                \
        else { failed++; printf("FAIL line %d: %s\n", __LINE__, #c); }  \
    } while (0)

typedef void (*add_fn)(int32_t *, const int32_t *, const int32_t *, size_t);

static size_t ref_find(const uint8_t *p, size_t n, int c)
{
    for (size_t i = 0; i < n; i++)
        if (p[i] == (uint8_t)c)
            return i;
    return n;
}

#define MAXN 70
#define GUARD 0x5A5A5A5A

static int check_add(add_fn fn, size_t n, size_t offset)
{
    int32_t a[MAXN + 8], b[MAXN + 8], out[MAXN + 8];
    for (size_t i = 0; i < MAXN + 8; i++) {
        a[i] = (int32_t)(i * 2654435761u);
        b[i] = (int32_t)(0x7FFFFFF0 + i * 7);
        out[i] = GUARD;
    }
    fn(out + offset, a + offset, b + offset, n);
    for (size_t i = 0; i < n; i++)
        if (out[offset + i] != (int32_t)((uint32_t)a[offset + i] + (uint32_t)b[offset + i]))
            return 0;
    for (size_t i = 0; i < offset; i++)
        if (out[i] != GUARD)
            return 0;
    for (size_t i = offset + n; i < MAXN + 8; i++)
        if (out[i] != GUARD)
            return 0;
    return 1;
}

static int check_all_sizes(add_fn fn)
{
    for (size_t n = 0; n <= MAXN; n++)
        for (size_t off = 0; off < 4; off++)
            if (!check_add(fn, n, off))
                return 0;
    return 1;
}

int main(void)
{
    int cpu_avx2 = __builtin_cpu_supports("avx2") != 0;
    CHECK(has_avx2() == cpu_avx2);

    uint8_t buf[80];
    for (size_t i = 0; i < sizeof buf; i++)
        buf[i] = (uint8_t)(i + 1);
    buf[40] = 200;
    buf[63] = 200;
    int ok = 1;
    for (size_t off = 0; off < 3; off++)
        for (size_t n = 0; n + off <= sizeof buf; n++)
            for (int c = 0; c < 256; c += 3)
                if (find_byte_sse2(buf + off, n, c) != ref_find(buf + off, n, c))
                    ok = 0;
    CHECK(ok);
    CHECK(find_byte_sse2(buf, 80, 200) == 40);
    CHECK(find_byte_sse2(buf, 40, 200) == 40);
    CHECK(find_byte_sse2(buf, 80, 0) == 80);
    CHECK(find_byte_sse2(buf, 0, 1) == 0);
    CHECK(find_byte_sse2(buf + 41, 39, 200) == 22);

    CHECK(check_all_sizes(add_i32_scalar));
    CHECK(check_all_sizes(add_i32_sse2));

    if (cpu_avx2) {
        CHECK(check_all_sizes(add_i32_avx2));
    } else {
        printf("SKIP add_i32_avx2: this CPU has no AVX2\n");
    }

    simd_force_off = 1;
    CHECK(check_all_sizes(add_i32));
    simd_force_off = 0;
    CHECK(check_all_sizes(add_i32));

    printf("%d passed, %d failed\n", passed, failed);
    return failed != 0;
}
