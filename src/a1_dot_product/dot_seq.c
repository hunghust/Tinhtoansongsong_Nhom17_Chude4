#include "dot_product.h"

double dot_product_seq(const double *u, const double *v, size_t n) {
    double sum = 0.0;
    for (size_t i = 0; i < n; i++) {
        sum += u[i] * v[i];
    }
    return sum;
}