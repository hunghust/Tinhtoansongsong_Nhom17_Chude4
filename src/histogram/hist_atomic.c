#include "histogram.h"
#include <omp.h>
#include <string.h>

// Phuong an 1: Histogram song song dung OpenMP atomic.
//
// Moi luong nhan mot khoi lien tiep cua mang data (schedule(static)) va cap nhat
// truc tiep vao mang bins dung chung. Moi phep tang bins[v]++ duoc bao ve bang
// #pragma omp atomic update, bien dich thanh lenh "lock add" tren x86-64, nen khong
// mat cap nhat khi nhieu luong cung tang mot bin.
//
// Bien dich voi -DNO_ATOMIC de bo atomic (ban doi chung co y co race condition):
// ket qua se sai va main_hist.c --verify in verified = 0.
void histogram_atomic(const int *data, size_t n, long long *bins, int num_bins, int num_threads) {
    if (!bins || num_bins <= 0) {
        return;
    }

    memset(bins, 0, (size_t)num_bins * sizeof(long long));
    if (!data || n == 0) {
        return;
    }

    int threads = (num_threads > 0) ? num_threads : 1;

    #pragma omp parallel for schedule(static) num_threads(threads)
    for (size_t i = 0; i < n; i++) {
        int bin_idx = data[i];
        if (bin_idx >= 0 && bin_idx < num_bins) {
#ifndef NO_ATOMIC
            #pragma omp atomic update
#endif
            bins[bin_idx]++;
        }
    }
}
