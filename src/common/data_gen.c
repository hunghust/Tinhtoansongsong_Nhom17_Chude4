#include "data_gen.h"
#include <stdio.h>
#include <stdlib.h>

// Thuat toan xorshift32: sinh so ngau nhien 32-bit cuc nhanh, khong phu thuoc RAND_MAX cua Windows
static inline uint32_t xorshift32(uint32_t *state) {
    uint32_t x = *state;
    x ^= x << 13;
    x ^= x >> 17;
    x ^= x << 5;
    *state = x;
    return x;
}

void generate_uniform_int(int *data, size_t n, int num_bins, uint32_t seed) {
    uint32_t state = (seed == 0) ? 123456789 : seed;
    for (size_t i = 0; i < n; i++) {
        data[i] = (int)(xorshift32(&state) % (uint32_t)num_bins);
    }
}

void generate_skewed_int(int *data, size_t n, int num_bins, double hot_ratio, uint32_t seed) {
    uint32_t state = (seed == 0) ? 987654321 : seed;
    // Nguong phan tach dua tren ti le hot_ratio tren mien uint32_t
    uint32_t threshold = (uint32_t)(hot_ratio * 4294967295.0);
    
    for (size_t i = 0; i < n; i++) {
        uint32_t r1 = xorshift32(&state);
        if (r1 < threshold) {
            data[i] = 0; // 90% roi vao bin nong so 0
        } else {
            uint32_t r2 = xorshift32(&state);
            data[i] = (int)(r2 % (uint32_t)num_bins); // 10% rai deu
        }
    }
}

int load_int_array_from_file(const char *filepath, int **out_data, size_t *out_n, int *out_bins) {
    FILE *fp = fopen(filepath, "r");
    if (!fp) {
        fprintf(stderr, "[ERROR] Cannot open file: %s\n", filepath);
        return -1;
    }

    size_t n;
    int num_bins;
    if (fscanf(fp, "%zu %d", &n, &num_bins) != 2) {
        fprintf(stderr, "[ERROR] Invalid file format header: %s\n", filepath);
        fclose(fp);
        return -1;
    }

    int *arr = (int *)malloc(n * sizeof(int));
    if (!arr) {
        fprintf(stderr, "[ERROR] Memory allocation failed for file data\n");
        fclose(fp);
        return -1;
    }

    for (size_t i = 0; i < n; i++) {
        if (fscanf(fp, "%d", &arr[i]) != 1) {
            fprintf(stderr, "[ERROR] Corrupted data at index %zu\n", i);
            free(arr);
            fclose(fp);
            return -1;
        }
    }

    fclose(fp);
    *out_data = arr;
    *out_n = n;
    *out_bins = num_bins;
    return 0;
}

int load_expected_hist_from_file(const char *filepath, long long **out_bins, int expected_bins) {
    FILE *fp = fopen(filepath, "r");
    if (!fp) {
        fprintf(stderr, "[ERROR] Cannot open file: %s\n", filepath);
        return -1;
    }

    int num_bins;
    if (fscanf(fp, "%d", &num_bins) != 1 || num_bins != expected_bins) {
        fprintf(stderr, "[ERROR] Bin count mismatch in expected file\n");
        fclose(fp);
        return -1;
    }

    long long *expected = (long long *)malloc(num_bins * sizeof(long long));
    if (!expected) {
        fclose(fp);
        return -1;
    }

    for (int b = 0; b < num_bins; b++) {
        if (fscanf(fp, "%lld", &expected[b]) != 1) {
            free(expected);
            fclose(fp);
            return -1;
        }
    }

    fclose(fp);
    *out_bins = expected;
    return 0;
}