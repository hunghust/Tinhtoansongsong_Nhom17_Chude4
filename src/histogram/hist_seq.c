#include "histogram.h"
#include <string.h>

void histogram_seq(const int *data, size_t n, long long *bins, int num_bins) {
    // Khoi tao tat ca cac bin ve 0
    memset(bins, 0, (size_t)num_bins * sizeof(long long));

    // Duyet qua toan bo tap du lieu va dem tan suat
    for (size_t i = 0; i < n; i++) {
        int bin_idx = data[i];
        if (bin_idx >= 0 && bin_idx < num_bins) {
            bins[bin_idx]++;
        }
    }
}