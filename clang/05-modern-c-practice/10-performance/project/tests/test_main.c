#include "check.h"
#include "perf.h"

#include <stdlib.h>
#include <string.h>

static uint32_t state = 99u;

static uint32_t rnd(void)
{
    state = state * 1664525u + 1013904223u;
    return state >> 8;
}

static void test_timer(void)
{
    uint64_t t0 = timer_now_ns();
    struct timespec ts = {.tv_sec = 0, .tv_nsec = 3000000};
    nanosleep(&ts, nullptr);
    uint64_t t1 = timer_now_ns();
    CHECK(t0 > 0);
    CHECK(t1 >= t0 + 2000000u);
    CHECK(t1 < t0 + 2000000000u);
}

static void check_matmul(size_t n)
{
    double *a = malloc(n * n * sizeof *a + 8);
    double *b = malloc(n * n * sizeof *b + 8);
    double *want = malloc(n * n * sizeof *want + 8);
    double *got = malloc(n * n * sizeof *got + 8);
    CHECK(a && b && want && got);
    for (size_t i = 0; i < n * n; i++) {
        a[i] = (double)(rnd() % 10) - 4.0;
        b[i] = (double)(rnd() % 10) - 4.0;
        got[i] = -12345.0;
    }
    matmul_naive(n, a, b, want);
    matmul_fast(n, a, b, got);
    for (size_t i = 0; i < n * n; i++) {
        CHECK(got[i] == want[i]);
    }
    free(a); free(b); free(want); free(got);
}

static void test_matmul_fast(void)
{
    check_matmul(1);
    check_matmul(2);
    check_matmul(17);
    check_matmul(64);
    double a[4] = {1, 2, 3, 4}, id[4] = {1, 0, 0, 1}, c[4] = {9, 9, 9, 9};
    matmul_fast(2, a, id, c);
    CHECK(c[0] == 1 && c[1] == 2 && c[2] == 3 && c[3] == 4);
    matmul_fast(0, a, id, c);
}

static void check_histogram(size_t n)
{
    uint8_t *data = malloc(n + 1);
    CHECK(data != nullptr);
    for (size_t i = 0; i < n; i++) {
        data[i] = (uint8_t)(rnd() % 7 == 0 ? 255 : rnd());
    }
    uint32_t want[256], got[256];
    memset(got, 0xFF, sizeof got);
    histogram_naive(data, n, want);
    histogram_fast(data, n, got);
    uint64_t total = 0;
    for (size_t b = 0; b < 256; b++) {
        CHECK(got[b] == want[b]);
        total += got[b];
    }
    CHECK(total == n);
    free(data);
}

static void test_histogram_fast(void)
{
    check_histogram(0);
    check_histogram(1);
    check_histogram(3);
    check_histogram(4);
    check_histogram(5);
    check_histogram(1003);
    check_histogram(100000);
}

static void test_count_below(void)
{
    enum { N = 1001 };
    int32_t v[N];
    for (size_t i = 0; i < N; i++) {
        v[i] = (int32_t)(rnd() % 2001) - 1000;
    }
    v[0] = INT32_MIN;
    v[1] = INT32_MAX;
    const int32_t limits[] = {INT32_MIN, -500, 0, 1, 500, INT32_MAX};
    for (size_t i = 0; i < sizeof limits / sizeof limits[0]; i++) {
        CHECK(count_below_branchless(v, N, limits[i]) == count_below_branchy(v, N, limits[i]));
    }
    CHECK(count_below_branchless(v, 0, 0) == 0);
    int32_t all[3] = {1, 2, 3};
    CHECK(count_below_branchless(all, 3, 10) == 3);
    CHECK(count_below_branchless(all, 3, 1) == 0);
    CHECK(count_below_branchless(all, 3, 3) == 2);
}

static void test_step_soa(void)
{
    enum { N = 37 };
    particle_aos aos[N];
    particles_soa soa;
    CHECK(soa_alloc(&soa, N));
    for (size_t i = 0; i < N; i++) {
        aos[i] = (particle_aos){(float)i, (float)(2 * i), (float)(i % 5) - 2.0f, 0.25f * (float)(i % 3)};
        soa.x[i] = aos[i].x;
        soa.y[i] = aos[i].y;
        soa.vx[i] = aos[i].vx;
        soa.vy[i] = aos[i].vy;
    }
    for (int step = 0; step < 3; step++) {
        step_aos(aos, N, 0.5f);
        step_soa(&soa, 0.5f);
    }
    for (size_t i = 0; i < N; i++) {
        CHECK(soa.x[i] == aos[i].x);
        CHECK(soa.y[i] == aos[i].y);
        CHECK(soa.vx[i] == aos[i].vx);
        CHECK(soa.vy[i] == aos[i].vy);
    }
    soa_free(&soa);
    CHECK(soa.x == nullptr && soa.n == 0);
}

int main(void)
{
    RUN(test_timer);
    RUN(test_matmul_fast);
    RUN(test_histogram_fast);
    RUN(test_count_below);
    RUN(test_step_soa);
    return check_summary();
}
