#include "histogram.h"
#include "../common/timer.h"
#include "../common/verify.h"
#include "../common/data_gen.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <omp.h>

int main(int argc, char *argv[]) {
    if (argc < 2) {
        fprintf(stderr, "Usage:\n");
        fprintf(stderr, "  Bench mode : %s <method: seq|atomic|reduction> <N> <bins> <dist: uniform|skewed> <threads> [--verify] [--header]\n", argv[0]);
        fprintf(stderr, "  File mode  : %s <method: seq|atomic|reduction> --file <data_path> <expected_path> <threads> [--header]\n", argv[0]);
        return 1;
    }

    const char *method = argv[1];
    int is_file_mode = 0;
    const char *data_path = NULL;
    const char *expected_path = NULL;

    size_t n = 0;
    int num_bins = 0;
    const char *dist = "uniform";
    int threads = 1;
    int do_verify = 0;
    int print_header = 0;

    // Phan tich tham so dong lenh
    if (argc >= 6 && strcmp(argv[2], "--file") == 0) {
        is_file_mode = 1;
        data_path = argv[3];
        expected_path = argv[4];
        threads = atoi(argv[5]);
        for (int i = 6; i < argc; i++) {
            if (strcmp(argv[i], "--header") == 0) print_header = 1;
        }
        do_verify = 1; // Mac dinh che do doc file luon kiem chung voi file expected
    } else if (argc >= 6) {
        n = (size_t)atoll(argv[2]);
        num_bins = atoi(argv[3]);
        dist = argv[4];
        threads = atoi(argv[5]);
        for (int i = 6; i < argc; i++) {
            if (strcmp(argv[i], "--verify") == 0) do_verify = 1;
            if (strcmp(argv[i], "--header") == 0) print_header = 1;
        }
    } else {
        fprintf(stderr, "[ERROR] Insufficient arguments.\n");
        return 1;
    }

    if (print_header) {
        print_csv_header();
    }

    TimingResult timing = {0};
    double t_start_total = omp_get_wtime();

    int *data = NULL;
    long long *expected_bins = NULL;

    // 1. Pha Nap / Khoi tao du lieu (init_time hoac io_time)
    if (is_file_mode) {
        double t_start_io = omp_get_wtime();
        if (load_int_array_from_file(data_path, &data, &n, &num_bins) != 0) {
            return 1;
        }
        if (load_expected_hist_from_file(expected_path, &expected_bins, num_bins) != 0) {
            free(data);
            return 1;
        }
        timing.io_time = omp_get_wtime() - t_start_io;
        timing.init_time = 0.0;
        dist = "file_sample";
    } else {
        double t_start_init = omp_get_wtime();
        data = (int *)malloc(n * sizeof(int));
        if (!data) {
            fprintf(stderr, "[ERROR] Memory allocation failed for data array (N = %zu)\n", n);
            return 1;
        }

        if (strcmp(dist, "skewed") == 0) {
            generate_skewed_int(data, n, num_bins, 0.90, 987654321);
        } else {
            generate_uniform_int(data, n, num_bins, 123456789);
        }
        timing.init_time = omp_get_wtime() - t_start_init;
        timing.io_time = 0.0;
    }

    // Cap phat mang ket qua cua thuat toan
    long long *bins = (long long *)calloc((size_t)num_bins, sizeof(long long));
    if (!bins) {
        fprintf(stderr, "[ERROR] Memory allocation failed for bins (num_bins = %d)\n", num_bins);
        free(data);
        if (expected_bins) free(expected_bins);
        return 1;
    }

    // 2. Pha Tinh toan chinh (compute_time)
    double t_start_compute = omp_get_wtime();

    if (strcmp(method, "seq") == 0) {
        histogram_seq(data, n, bins, num_bins);
    } else if (strcmp(method, "atomic") == 0) {
        histogram_atomic(data, n, bins, num_bins, threads);
    } else if (strcmp(method, "reduction") == 0) {
        histogram_reduction(data, n, bins, num_bins, threads);
    } else {
        fprintf(stderr, "[ERROR] Unknown method: %s\n", method);
        free(data);
        free(bins);
        if (expected_bins) free(expected_bins);
        return 1;
    }

    timing.compute_time = omp_get_wtime() - t_start_compute;
    timing.total_time = omp_get_wtime() - t_start_total;

    // 3. Pha Kiem chung tinh dung dan (verified)
    int verified = 1;
    if (do_verify) {
        if (is_file_mode) {
            verified = verify_histogram(expected_bins, bins, num_bins, n);
        } else {
            // Voi che do sinh du lieu RAM: chay them ban seq de lam chuan (neu dang chay ban song song)
            if (strcmp(method, "seq") == 0) {
                // Ban than ban seq chi can kiem tra tong so dem phan tu co du N khong
                long long sum = 0;
                for (int b = 0; b < num_bins; b++) sum += bins[b];
                verified = ((size_t)sum == n) ? 1 : 0;
            } else {
                long long *ref_bins = (long long *)calloc((size_t)num_bins, sizeof(long long));
                histogram_seq(data, n, ref_bins, num_bins);
                verified = verify_histogram(ref_bins, bins, num_bins, n);
                free(ref_bins);
            }
        }
    }

    // 4. Xuat dong CSV chuan
    print_csv_row("histogram", method, n, num_bins, dist, threads, timing, verified);

    // Giai phong tai nguyen
    free(data);
    free(bins);
    if (expected_bins) free(expected_bins);

    return 0;
}