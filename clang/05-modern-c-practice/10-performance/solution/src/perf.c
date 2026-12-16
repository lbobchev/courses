#define _POSIX_C_SOURCE 200809L
#include "perf.h"

#include <stdlib.h>
#include <string.h>
#include <time.h>

uint64_t timer_now_ns(void)
{
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return (uint64_t)ts.tv_sec * 1000000000u + (uint64_t)ts.tv_nsec;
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
    for (size_t i = 0; i < n * n; i++) {
        c[i] = 0.0;
    }
    for (size_t i = 0; i < n; i++) {
        for (size_t k = 0; k < n; k++) {
            const double aik = a[i * n + k];
            for (size_t j = 0; j < n; j++) {
                c[i * n + j] += aik * b[k * n + j];
            }
        }
    }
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
    uint32_t sub[4][256] = {};
    size_t i = 0;
    for (; i + 4 <= n; i += 4) {
        sub[0][data[i]]++;
        sub[1][data[i + 1]]++;
        sub[2][data[i + 2]]++;
        sub[3][data[i + 3]]++;
    }
    for (; i < n; i++) {
        sub[0][data[i]]++;
    }
    for (size_t b = 0; b < 256; b++) {
        counts[b] = sub[0][b] + sub[1][b] + sub[2][b] + sub[3][b];
    }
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
    size_t count = 0;
    for (size_t i = 0; i < n; i++) {
        count += (size_t)(v[i] < limit);
    }
    return count;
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
    float *restrict x = p->x;
    float *restrict y = p->y;
    const float *restrict vx = p->vx;
    const float *restrict vy = p->vy;
    for (size_t i = 0; i < p->n; i++) {
        x[i] += vx[i] * dt;
    }
    for (size_t i = 0; i < p->n; i++) {
        y[i] += vy[i] * dt;
    }
}
