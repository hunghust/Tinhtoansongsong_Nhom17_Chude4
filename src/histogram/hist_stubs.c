#include "histogram.h"
#include <stdio.h>

// Ham gia lap tam thoi cho den khi Thanh vien 2 nop code hoan chinh
void histogram_atomic(const int *data, size_t n, long long *bins, int num_bins, int num_threads) {
    (void)data; (void)n; (void)bins; (void)num_bins; (void)num_threads;
    fprintf(stderr, "[STUB] histogram_atomic chua duoc cai dat boi Thanh vien 2.\n");
}

// Ham gia lap tam thoi cho den khi Thanh vien 3 nop code hoan chinh
void histogram_reduction(const int *data, size_t n, long long *bins, int num_bins, int num_threads) {
    (void)data; (void)n; (void)bins; (void)num_bins; (void)num_threads;
    fprintf(stderr, "[STUB] histogram_reduction chua duoc cai dat boi Thanh vien 3.\n");
}