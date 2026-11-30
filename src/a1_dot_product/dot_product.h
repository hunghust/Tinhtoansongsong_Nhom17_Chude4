#ifndef DOT_PRODUCT_H
#define DOT_PRODUCT_H

#include <stddef.h>

// Tich vo huong tuan tu (Baseline)
double dot_product_seq(const double *u, const double *v, size_t n);

// Tich vo huong song song su dung OpenMP reduction
double dot_product_omp(const double *u, const double *v, size_t n, int num_threads);

#endif // DOT_PRODUCT_H