#ifndef PERF_H
#define PERF_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

typedef struct {
    float x, y, vx, vy;
} particle_aos;

typedef struct {
    float *x, *y, *vx, *vy;
    size_t n;
} particles_soa;

uint64_t timer_now_ns(void);

void matmul_naive(size_t n, const double *a, const double *b, double *c);
void matmul_fast(size_t n, const double *restrict a, const double *restrict b, double *restrict c);

void histogram_naive(const uint8_t *data, size_t n, uint32_t counts[256]);
void histogram_fast(const uint8_t *restrict data, size_t n, uint32_t counts[restrict 256]);

size_t count_below_branchy(const int32_t *v, size_t n, int32_t limit);
size_t count_below_branchless(const int32_t *v, size_t n, int32_t limit);

bool soa_alloc(particles_soa *p, size_t n);
void soa_free(particles_soa *p);
void step_aos(particle_aos *p, size_t n, float dt);
void step_soa(particles_soa *p, float dt);

#endif
