#include "../banner.h"
#include "../bitutil.h"
#include "../safeint.h"
#include "../secret.h"

#include <limits.h>
#include <stdio.h>
#include <string.h>

static int passed;
static int failed;

#define CHECK(cond)                                                         \
    do {                                                                    \
        if (cond) {                                                         \
            passed++;                                                       \
        } else {                                                            \
            failed++;                                                       \
            fprintf(stderr, "FAIL %s:%d: %s\n", __FILE__, __LINE__, #cond); \
        }                                                                   \
    } while (0)

static void test_add_sub_mul(void)
{
    int32_t r = 7;
    CHECK(safe_add_i32(1, 2, &r) == INT_OK && r == 3);
    CHECK(safe_add_i32(INT32_MAX, 1, &r) == INT_OVERFLOW && r == 3);
    CHECK(safe_add_i32(INT32_MIN, -1, &r) == INT_OVERFLOW && r == 3);
    CHECK(safe_add_i32(INT32_MAX, INT32_MIN, &r) == INT_OK && r == -1);

    CHECK(safe_sub_i32(5, 8, &r) == INT_OK && r == -3);
    CHECK(safe_sub_i32(INT32_MIN, 1, &r) == INT_OVERFLOW && r == -3);
    CHECK(safe_sub_i32(0, INT32_MIN, &r) == INT_OVERFLOW && r == -3);

    CHECK(safe_mul_i32(46340, 46340, &r) == INT_OK && r == 2147395600);
    CHECK(safe_mul_i32(46341, 46341, &r) == INT_OVERFLOW && r == 2147395600);
    CHECK(safe_mul_i32(INT32_MIN, -1, &r) == INT_OVERFLOW);
    CHECK(safe_mul_i32(0, INT32_MIN, &r) == INT_OK && r == 0);
}

static void test_div(void)
{
    int32_t r = 9;
    CHECK(safe_div_i32(7, 2, &r) == INT_OK && r == 3);
    CHECK(safe_div_i32(-7, 2, &r) == INT_OK && r == -3);
    r = 9;
    CHECK(safe_div_i32(1, 0, &r) == INT_DIV_ZERO && r == 9);
    CHECK(safe_div_i32(INT32_MIN, -1, &r) == INT_OVERFLOW && r == 9);
    CHECK(safe_div_i32(INT32_MIN, 1, &r) == INT_OK && r == INT32_MIN);
}

static void test_sum_and_bytes(void)
{
    uint32_t values[] = {1, 2, 3, 4};
    uint32_t total = 99;
    CHECK(safe_sum_u32(values, 4, &total) == INT_OK && total == 10);
    CHECK(safe_sum_u32(nullptr, 0, &total) == INT_OK && total == 0);
    total = 99;
    CHECK(safe_sum_u32(nullptr, 3, &total) == INT_BAD_ARG && total == 99);
    uint32_t big[] = {UINT32_MAX, 1};
    CHECK(safe_sum_u32(big, 2, &total) == INT_OVERFLOW && total == 99);
    uint32_t edge[] = {UINT32_MAX - 1, 1};
    CHECK(safe_sum_u32(edge, 2, &total) == INT_OK && total == UINT32_MAX);

    size_t bytes = 5;
    CHECK(safe_array_bytes(100, sizeof(int), &bytes) == INT_OK && bytes == 100 * sizeof(int));
    CHECK(safe_array_bytes(SIZE_MAX / 2 + 1, 2, &bytes) == INT_OVERFLOW);
    CHECK(bytes == 100 * sizeof(int));
    CHECK(safe_array_bytes(0, 8, &bytes) == INT_OK && bytes == 0);
}

static void test_status_text(void)
{
    CHECK(strcmp(int_status_text(INT_OK), "ok") == 0);
    CHECK(strcmp(int_status_text(INT_OVERFLOW), "overflow") == 0);
    CHECK(strcmp(int_status_text(INT_DIV_ZERO), "division by zero") == 0);
    CHECK(strcmp(int_status_text(INT_BAD_ARG), "bad argument") == 0);
    static_assert(sizeof(int_status) == 1);
}

static void test_bits(void)
{
    CHECK(bits_popcount(0) == 0);
    CHECK(bits_popcount(0b1011'0000) == 3);
    CHECK(bits_popcount(UINT32_MAX) == 32);

    CHECK(bits_is_pow2(1));
    CHECK(bits_is_pow2(0x80000000u));
    CHECK(!bits_is_pow2(0));
    CHECK(!bits_is_pow2(6));

    uint32_t p = 77;
    CHECK(bits_ceil_pow2(0, &p) && p == 1);
    CHECK(bits_ceil_pow2(1, &p) && p == 1);
    CHECK(bits_ceil_pow2(5, &p) && p == 8);
    CHECK(bits_ceil_pow2(1'000'000, &p) && p == 1'048'576);
    CHECK(bits_ceil_pow2(0x80000000u, &p) && p == 0x80000000u);
    p = 77;
    CHECK(!bits_ceil_pow2(0x80000001u, &p) && p == 77);

    CHECK(bits_width(0) == 0);
    CHECK(bits_width(5) == 3);
    CHECK(bits_width(UINT32_MAX) == 32);

    CHECK(bits_lowest_set(0) == -1);
    CHECK(bits_lowest_set(8) == 3);
    CHECK(bits_lowest_set(0x80000000u) == 31);
}

static void test_extract_and_rotate(void)
{
    CHECK(bits_extract(0xABCD1234u, 0, 4) == 0x4);
    CHECK(bits_extract(0xABCD1234u, 4, 8) == 0x23);
    CHECK(bits_extract(0xABCD1234u, 16, 16) == 0xABCD);
    CHECK(bits_extract(0xABCD1234u, 0, 32) == 0xABCD1234u);
    CHECK(bits_extract(0xABCD1234u, 28, 8) == 0xA);
    CHECK(bits_extract(0xABCD1234u, 0, 0) == 0);
    CHECK(bits_extract(0xABCD1234u, 32, 4) == 0);

    CHECK(bits_rotl(0x80000001u, 1) == 0x00000003u);
    CHECK(bits_rotl(0x12345678u, 0) == 0x12345678u);
    CHECK(bits_rotl(0x12345678u, 32) == 0x12345678u);
    CHECK(bits_rotl(0x12345678u, 4) == 0x23456781u);
    CHECK(bits_rotl(0x12345678u, 36) == 0x23456781u);
}

static void test_bitint(void)
{
    static_assert(BITINT_MAXWIDTH >= 24);
    u24 v = 0;
    CHECK(u24_from_u32(0xFFFFFFu, &v) && u24_to_u32(v) == 0xFFFFFFu);
    CHECK(!u24_from_u32(0x1000000u, &v) && u24_to_u32(v) == 0xFFFFFFu);

    u24 max = 0xFFFFFFuwb;
    u24 one = 1uwb;
    CHECK(u24_to_u32(u24_add_wrap(max, one)) == 0);
    CHECK(u24_to_u32(u24_add_wrap(max, max)) == 0xFFFFFEu);
    CHECK(u24_to_u32(u24_add_wrap(5uwb, 6uwb)) == 11);

    u24 out = 3;
    CHECK(u24_add_checked(100uwb, 200uwb, &out) && u24_to_u32(out) == 300);
    CHECK(!u24_add_checked(max, one, &out) && u24_to_u32(out) == 300);
    CHECK(u24_add_checked(0xFFFFFEuwb, one, &out) && u24_to_u32(out) == 0xFFFFFF);
}

static void test_secret_wipe(void)
{
    char key[32];
    memset(key, 'k', sizeof key);
    secret_wipe(key, sizeof key);
    bool all_zero = true;
    for (size_t i = 0; i < sizeof key; i++) {
        if (key[i] != 0) {
            all_zero = false;
        }
    }
    CHECK(all_zero);

    char part[8];
    memset(part, 'x', sizeof part);
    secret_wipe(part, 4);
    CHECK(part[3] == 0 && part[4] == 'x');
}

static void test_banner(void)
{
    size_t length = 0;
    const unsigned char *text = banner_data(&length);
    CHECK(length == 9);
    CHECK(length == 9 && text != nullptr && memcmp(text, "C23 tour\n", 9) == 0);
}

static void test_language_features(void)
{
    constexpr int LIMIT = 4;
    int table[LIMIT] = {};
    CHECK(sizeof table / sizeof table[0] == 4);

    const int read_only = 5;
    typeof_unqual(read_only) copy = read_only;
    copy++;
    CHECK(copy == 6);

    auto inferred = 3.5f;
    CHECK(sizeof inferred == sizeof(float));

    int *none = nullptr;
    CHECK(none == nullptr);
    CHECK(true && !false);
}

int main(void)
{
    test_add_sub_mul();
    test_div();
    test_sum_and_bytes();
    test_status_text();
    test_bits();
    test_extract_and_rotate();
    test_bitint();
    test_secret_wipe();
    test_banner();
    test_language_features();
    printf("%d passed, %d failed\n", passed, failed);
    return failed == 0 ? 0 : 1;
}
