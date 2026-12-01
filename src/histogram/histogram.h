#ifndef HISTOGRAM_H
#define HISTOGRAM_H

#include <stddef.h>

// 1. Thuat toan tuan tu (Thanh vien 1 - Ground Truth)
void histogram_seq(const int *data, size_t n, long long *bins, int num_bins);

// 2. Thuat toan song song - Phuong an 1: Atomic (Thanh vien 2)
void histogram_atomic(const int *data, size_t n, long long *bins, int num_bins, int num_threads);

// 3. Thuat toan song song - Phuong an 2: Local Reduction (Thanh vien 3)
void histogram_reduction(const int *data, size_t n, long long *bins, int num_bins, int num_threads);

#endif // HISTOGRAM_H