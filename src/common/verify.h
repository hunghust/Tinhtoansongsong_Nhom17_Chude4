#ifndef VERIFY_H
#define VERIFY_H

#include <stdio.h>
#include <math.h>
#include <stddef.h>

// Kiem chung tich vo huong (so sanh sai so tuong doi)
static inline int verify_dot_product(double ref, double test, double tol) {
    double diff = fabs(ref - test);
    double max_val = fmax(1.0, fmax(fabs(ref), fabs(test)));
    if (diff <= tol * max_val) {
        return 1; // PASS
    }
    fprintf(stderr, "[VERIFY ERROR] Dot Product mismatch: ref=%.8f, test=%.8f, diff=%.8e\n",
            ref, test, diff);
    return 0; // FAIL
}

// Kiem chung Histogram: so sanh tung bin va tong so phan tu
static inline int verify_histogram(const long long *ref, const long long *test, 
                                   int num_bins, size_t expected_n) {
    long long total_count = 0;
    for (int b = 0; b < num_bins; b++) {
        if (ref[b] != test[b]) {
            fprintf(stderr, "[VERIFY ERROR] Bin %d mismatch: ref=%lld, test=%lld\n",
                    b, ref[b], test[b]);
            return 0; // FAIL
        }
        total_count += test[b];
    }
    if ((size_t)total_count != expected_n) {
        fprintf(stderr, "[VERIFY ERROR] Total sum mismatch: expected=%zu, got=%lld\n",
                expected_n, total_count);
        return 0; // FAIL
    }
    return 1; // PASS
}

#endif // VERIFY_H