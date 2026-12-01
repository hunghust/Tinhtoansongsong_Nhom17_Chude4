#include "dot_product.h"
#include <omp.h>

double dot_product_omp(const double *u, const double *v, size_t n, int num_threads) {
    double sum = 0.0;

    #pragma omp parallel for num_threads(num_threads) reduction(+:sum) schedule(static)
    for (size_t i = 0; i < n; i++) {
        sum += u[i] * v[i];
    }

    return sum;
}