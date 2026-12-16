#define _POSIX_C_SOURCE 200809L
#include "perf.h"

#include <stdlib.h>
#include <string.h>
#include <time.h>

uint64_t timer_now_ns(void)
{
    /* TODO(1): return CLOCK_MONOTONIC time in nanoseconds with clock_gettime. */
    return 0;
}

void matmul_naive(size_t n, const double *a, const double *b, double *c)
{
    for (size_t i = 0; i < n; i++) {
        for (size_t j = 0; j < n; j++) {
            double sum = 0.0;
            for (size_t k = 0; k < n; k++) {
                sum += a[i * n + k] * b[k * n + j];
            }
            c[i * n + j] = sum;
        }
    }
}

void matmul_fast(size_t n, const double *restrict a, const double *restrict b, double *restrict c)
{
    /* TODO(2): same result as matmul_naive, but loop in i, k, j order so that b and c are read row by row.
       Clear c first. */
    (void)n;
    (void)a;
    (void)b;
    (void)c;
}

void histogram_naive(const uint8_t *data, size_t n, uint32_t counts[256])
{
    memset(counts, 0, 256 * sizeof counts[0]);
    for (size_t i = 0; i < n; i++) {
        counts[data[i]]++;
    }
}

void histogram_fast(const uint8_t *restrict data, size_t n, uint32_t counts[restrict 256])
{
    /* TODO(3): use four separate tables of 256 counters, count bytes i, i+1, i+2, i+3 in different tables,
       then add the tables into counts. Handle the last n % 4 bytes. */
    (void)data;
    (void)n;
    (void)counts;
}

size_t count_below_branchy(const int32_t *v, size_t n, int32_t limit)
{
    size_t count = 0;
    for (size_t i = 0; i < n; i++) {
        if (v[i] < limit) {
            count++;
        }
    }
    return count;
}

size_t count_below_branchless(const int32_t *v, size_t n, int32_t limit)
{
    /* TODO(4): count values below limit without an if: add the result of the comparison. */
    (void)v;
    (void)n;
    (void)limit;
    return 0;
}

bool soa_alloc(particles_soa *p, size_t n)
{
    float *base = calloc(n * 4 + 1, sizeof(float));
    if (base == nullptr) {
        return false;
    }
    p->x = base;
    p->y = base + n;
    p->vx = base + 2 * n;
    p->vy = base + 3 * n;
    p->n = n;
    return true;
}

void soa_free(particles_soa *p)
{
    free(p->x);
    *p = (particles_soa){};
}

void step_aos(particle_aos *p, size_t n, float dt)
{
    for (size_t i = 0; i < n; i++) {
        p[i].x += p[i].vx * dt;
        p[i].y += p[i].vy * dt;
    }
}

void step_soa(particles_soa *p, float dt)
{
    /* TODO(5): x += vx * dt and y += vy * dt, in two simple loops over the separate arrays.
       Use restrict pointers so that the compiler can vectorize. */
    (void)p;
    (void)dt;
}
