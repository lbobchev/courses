#include "perf.h"

#include <stdio.h>
#include <stdlib.h>

static volatile uint64_t sink;

static uint32_t rng_state = 12345u;

static uint32_t next_rand(void)
{
    rng_state = rng_state * 1664525u + 1013904223u;
    return rng_state >> 8;
}

#define BEST_OF 5

#define TIME_IT(label, stmt)                                                 \
    do {                                                                     \
        uint64_t best_ = UINT64_MAX;                                         \
        for (int r_ = 0; r_ < BEST_OF; r_++) {                               \
            uint64_t t0_ = timer_now_ns();                                   \
            stmt;                                                            \
            uint64_t dt_ = timer_now_ns() - t0_;                             \
            if (dt_ < best_) {                                               \
                best_ = dt_;                                                 \
            }                                                                \
        }                                                                    \
        printf("%-28s %9.3f ms\n", label, (double)best_ / 1e6);              \
    } while (0)

int main(void)
{
    const size_t mn = 384;
    double *a = malloc(mn * mn * sizeof *a);
    double *b = malloc(mn * mn * sizeof *b);
    double *c = malloc(mn * mn * sizeof *c);
    const size_t hn = 1u << 24;
    uint8_t *bytes = malloc(hn);
    const size_t vn = 1u << 22;
    int32_t *vals = malloc(vn * sizeof *vals);
    const size_t pn = 1u << 20;
    particle_aos *aos = calloc(pn, sizeof *aos);
    particles_soa soa;
    if (!a || !b || !c || !bytes || !vals || !aos || !soa_alloc(&soa, pn)) {
        fputs("out of memory\n", stderr);
        return 1;
    }
    for (size_t i = 0; i < mn * mn; i++) {
        a[i] = (double)(next_rand() % 8);
        b[i] = (double)(next_rand() % 8);
    }
    for (size_t i = 0; i < hn; i++) {
        bytes[i] = (uint8_t)next_rand();
    }
    for (size_t i = 0; i < vn; i++) {
        vals[i] = (int32_t)(next_rand() % 1000u);
    }
    for (size_t i = 0; i < pn; i++) {
        aos[i].vx = aos[i].vy = soa.vx[i] = soa.vy[i] = 1.0f;
    }

    static uint32_t counts[256];
    TIME_IT("matmul_naive 384", (matmul_naive(mn, a, b, c), sink += (uint64_t)c[0]));
    TIME_IT("matmul_fast 384", (matmul_fast(mn, a, b, c), sink += (uint64_t)c[0]));
    TIME_IT("histogram_naive 16 MiB", (histogram_naive(bytes, hn, counts), sink += counts[7]));
    TIME_IT("histogram_fast 16 MiB", (histogram_fast(bytes, hn, counts), sink += counts[7]));
    TIME_IT("count_below_branchy", sink += count_below_branchy(vals, vn, 500));
    TIME_IT("count_below_branchless", sink += count_below_branchless(vals, vn, 500));
    TIME_IT("step_aos 1M", (step_aos(aos, pn, 0.5f), sink += (uint64_t)aos[0].x));
    TIME_IT("step_soa 1M", (step_soa(&soa, 0.5f), sink += (uint64_t)soa.x[0]));

    free(a); free(b); free(c); free(bytes); free(vals); free(aos);
    soa_free(&soa);
    printf("checksum %llu\n", (unsigned long long)sink);
    return 0;
}
