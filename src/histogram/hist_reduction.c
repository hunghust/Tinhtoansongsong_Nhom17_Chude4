#include "histogram.h"
#include <omp.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

// Moi cache line x86-64 rong 64 byte = 8 phan tu long long; dem bo nho theo boi so 8
// de cac mang cuc bo cua cac luong lien ke khong bi false sharing.
#define CACHE_LINE_LL 8

void histogram_reduction(const int *data, size_t n, long long *bins, int num_bins, int num_threads) {
    if (!bins || num_bins <= 0) {
        return;
    }

    memset(bins, 0, (size_t)num_bins * sizeof(long long));
    if (!data || n == 0) {
        return;
    }

    int threads = (num_threads > 0) ? num_threads : 1;
    size_t stride = (((size_t)num_bins + CACHE_LINE_LL - 1) / CACHE_LINE_LL) * CACHE_LINE_LL;

    long long *local_all = (long long *)calloc((size_t)threads * stride, sizeof(long long));
    if (!local_all) {
        fprintf(stderr, "[ERROR] Memory allocation failed for local histograms (threads=%d, bins=%d)\n",
                threads, num_bins);
        return;
    }

    int actual_threads = 1;

    #pragma omp parallel num_threads(threads)
    {
        int tid = omp_get_thread_num();
        long long *local_bins = local_all + (size_t)tid * stride;

        #pragma omp single
        {
            actual_threads = omp_get_num_threads();
        }

        // Pha dem song song khong dung atomic: moi luong chi ghi vao mang cuc bo cua rieng minh
        #pragma omp for schedule(static)
        for (size_t i = 0; i < n; i++) {
            int bin_idx = data[i];
            if (bin_idx >= 0 && bin_idx < num_bins) {
                local_bins[bin_idx]++;
            }
        }
    }

    // Pha thu gom (reduction) tuan tu sau rao chan: gop mang cuc bo cac luong vao bins chung
    for (int t = 0; t < actual_threads; t++) {
        const long long *local_bins = local_all + (size_t)t * stride;
        for (int b = 0; b < num_bins; b++) {
            bins[b] += local_bins[b];
        }
    }

    free(local_all);
}
