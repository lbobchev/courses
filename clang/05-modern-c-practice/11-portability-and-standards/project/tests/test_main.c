#include "check.h"
#include "port.h"

#include <stdalign.h>
#include <stdlib.h>
#include <string.h>

#if PORT_HAS_THREADS
#include <threads.h>
#endif

#ifndef EXPECT_STD
#define EXPECT_STD "C23"
#endif

static void test_std_name(void)
{
    CHECK(strcmp(port_std_name(202311L), "C23") == 0);
    CHECK(strcmp(port_std_name(202000L), "C23") == 0);
    CHECK(strcmp(port_std_name(201900L), "C17") == 0);
    CHECK(strcmp(port_std_name(201710L), "C17") == 0);
    CHECK(strcmp(port_std_name(201112L), "C11") == 0);
    CHECK(strcmp(port_std_name(199901L), "C99") == 0);
    CHECK(strcmp(port_std_name(199409L), "C95") == 0);
    CHECK(strcmp(port_std_name(0L), "C89") == 0);
    CHECK(strcmp(port_std_name(PORT_STDC_VERSION), EXPECT_STD) == 0);
}

static void test_load_store(void)
{
    const unsigned char bytes[4] = {0x12, 0x34, 0x56, 0x78};
    CHECK(port_load_be32(bytes) == 0x12345678u);
    CHECK(port_load_le32(bytes) == 0x78563412u);
    const unsigned char high[4] = {0xFF, 0x80, 0x00, 0x01};
    CHECK(port_load_be32(high) == 0xFF800001u);
    CHECK(port_load_le32(high) == 0x010080FFu);
    unsigned char out[4] = {0};
    port_store_be32(out, 0xDEADBEEFu);
    CHECK(out[0] == 0xDE && out[1] == 0xAD && out[2] == 0xBE && out[3] == 0xEF);
    CHECK(port_load_be32(out) == 0xDEADBEEFu);
}

static void test_host_endian(void)
{
    const uint32_t one = 1;
    unsigned char first;
    memcpy(&first, &one, 1);
    CHECK(port_host_is_little_endian() == (first == 1));
    CHECK(port_bswap32(0x12345678u) == 0x78563412u);
    CHECK(port_bswap32(0u) == 0u);
    CHECK(port_bswap32(0xFF000000u) == 0x000000FFu);
    CHECK(port_bswap32(port_bswap32(0xCAFEBABEu)) == 0xCAFEBABEu);
}

static void test_alignment(void)
{
    CHECK(port_align_up(0, 8) == 0);
    CHECK(port_align_up(1, 8) == 8);
    CHECK(port_align_up(8, 8) == 8);
    CHECK(port_align_up(9, 16) == 16);
    CHECK(port_align_up(5, 1) == 5);
    CHECK(port_align_up(5, 3) == 0);
    CHECK(port_align_up(5, 0) == 0);
    CHECK(port_align_up(SIZE_MAX, 16) == 0);

    alignas(64) unsigned char buf[128];
    CHECK(port_is_aligned(buf, 64));
    CHECK(port_is_aligned(buf, 1));
    CHECK(!port_is_aligned(buf + 1, 2));
    CHECK(!port_is_aligned(buf, 3));
    CHECK(alignof(max_align_t) >= alignof(long long));

    const size_t aligns[] = {1, 2, 8, 16, 64, 4096};
    for (size_t i = 0; i < sizeof aligns / sizeof aligns[0]; i++) {
        void *p = port_aligned_alloc(aligns[i], 100);
        CHECK(p != NULL);
        CHECK(port_is_aligned(p, aligns[i]));
        if (p != NULL) {
            memset(p, 0xAB, 100);
        }
        port_aligned_free(p);
    }
    CHECK(port_aligned_alloc(3, 10) == NULL);
    CHECK(port_aligned_alloc(0, 10) == NULL);
    CHECK(port_aligned_alloc(16, 0) == NULL);
    CHECK(port_aligned_alloc(16, SIZE_MAX) == NULL);
    port_aligned_free(NULL);
}

static void test_features(void)
{
    char buf[256];
    size_t n = port_features(buf, sizeof buf);
    CHECK(n == strlen(buf));
    CHECK(strncmp(buf, "std=" EXPECT_STD " ", 4 + strlen(EXPECT_STD) + 1) == 0);
    CHECK(strstr(buf, PORT_HAS_ATOMICS ? "atomics=1" : "atomics=0") != NULL);
    CHECK(strstr(buf, PORT_HAS_THREADS ? "threads=1" : "threads=0") != NULL);
    CHECK(strstr(buf, PORT_HAS_VLA ? "vla=1" : "vla=0") != NULL);
    CHECK(strstr(buf, PORT_HAS_COMPLEX ? "complex=1" : "complex=0") != NULL);
    CHECK(strstr(buf, port_host_is_little_endian() ? "endian=little" : "endian=big") != NULL);
    CHECK(strstr(buf, PORT_WINDOWS ? "os=windows" : (PORT_POSIX ? "os=posix" : "os=other")) != NULL);

    char small[13];
    memset(small, 'Z', sizeof small);
    small[12] = '\0';
    size_t need = port_features(small, 10);
    CHECK(need == n);
    CHECK(strlen(small) == 9);
    CHECK(strncmp(small, buf, 9) == 0);
    CHECK(small[10] == 'Z' && small[11] == 'Z');
    CHECK(port_features(NULL, 0) == n);
}

static void test_path_join(void)
{
    char out[32];
    CHECK(port_path_join_sep(out, sizeof out, '/', "usr", "lib") == 7 && strcmp(out, "usr/lib") == 0);
    CHECK(port_path_join_sep(out, sizeof out, '\\', "C:", "tmp") == 6 && strcmp(out, "C:\\tmp") == 0);
    CHECK(port_path_join_sep(out, sizeof out, '/', "usr/", "lib") == 7 && strcmp(out, "usr/lib") == 0);
    CHECK(port_path_join_sep(out, sizeof out, '\\', "C:\\", "tmp") == 6 && strcmp(out, "C:\\tmp") == 0);
    CHECK(port_path_join_sep(out, sizeof out, '/', "a", "/b") == 3 && strcmp(out, "a/b") == 0);
    CHECK(port_path_join_sep(out, sizeof out, '/', "", "b") == 1 && strcmp(out, "b") == 0);
    CHECK(port_path_join_sep(out, sizeof out, '/', "/", "b") == 2 && strcmp(out, "/b") == 0);
    CHECK(port_path_join_sep(out, sizeof out, '/', "a", "") == 1 && strcmp(out, "a") == 0);
    CHECK(port_path_join_sep(out, sizeof out, '/', "", "") == 0 && out[0] == '\0');
    CHECK(port_path_join_sep(out, 7, '/', "usr", "lib") == -1 && out[0] == '\0');
    CHECK(port_path_join_sep(out, 8, '/', "usr", "lib") == 7);
    CHECK(port_path_join_sep(out, 0, '/', "usr", "lib") == -1);
    CHECK(port_path_join(out, sizeof out, "x", "y") == 3 && out[1] == PORT_PATH_SEP);
}

static void test_counter(void)
{
    port_counter c;
    port_counter_init(&c, 5);
    CHECK(port_counter_get(&c) == 5);
    CHECK(port_counter_add(&c, 3) == 8);
    CHECK(port_counter_add(&c, -10) == -2);
    CHECK(port_counter_get(&c) == -2);
}

#if PORT_HAS_THREADS
enum { THREADS = 4, PER_THREAD = 20000 };

static int worker(void *arg)
{
    port_counter *c = arg;
    for (int i = 0; i < PER_THREAD; i++) {
        port_counter_add(c, 1);
    }
    return 0;
}
#endif

static void test_counter_threads(void)
{
#if PORT_HAS_THREADS && PORT_HAS_ATOMICS
    port_counter c;
    port_counter_init(&c, 0);
    thrd_t t[THREADS];
    for (int i = 0; i < THREADS; i++) {
        CHECK(thrd_create(&t[i], worker, &c) == thrd_success);
    }
    for (int i = 0; i < THREADS; i++) {
        thrd_join(t[i], NULL);
    }
    CHECK(port_counter_get(&c) == (long)THREADS * PER_THREAD);
#endif
}

int main(void)
{
    RUN(test_std_name);
    RUN(test_load_store);
    RUN(test_host_endian);
    RUN(test_alignment);
    RUN(test_features);
    RUN(test_path_join);
    RUN(test_counter);
    RUN(test_counter_threads);
    return check_summary();
}
