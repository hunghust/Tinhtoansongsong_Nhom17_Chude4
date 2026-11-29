#ifndef DATA_GEN_H
#define DATA_GEN_H

#include <stddef.h>
#include <stdint.h>

// Sinh mang so nguyen phan phoi deu trong doan [0, num_bins - 1]
void generate_uniform_int(int *data, size_t n, int num_bins, uint32_t seed);

// Sinh mang so nguyen phan phoi lech (hot_ratio tap trung vao bin 0)
void generate_skewed_int(int *data, size_t n, int num_bins, double hot_ratio, uint32_t seed);

// Doc file du lieu mau tu dia (tra ve 0 neu thanh cong, -1 neu loi)
int load_int_array_from_file(const char *filepath, int **out_data, size_t *out_n, int *out_bins);

// Doc file dap an mau cua histogram
int load_expected_hist_from_file(const char *filepath, long long **out_bins, int expected_bins);

#endif // DATA_GEN_H