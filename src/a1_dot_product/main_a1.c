#include "dot_product.h"
#include "../common/timer.h"
#include "../common/verify.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <omp.h>

int main(int argc, char *argv[]) {
    if (argc < 4) {
        fprintf(stderr, "Usage: %s <method: seq|omp> <N> <threads> [--verify] [--header]\n", argv[0]);
        return 1;
    }

    const char *method = argv[1];
    size_t n = (size_t)atoll(argv[2]);
    int threads = atoi(argv[3]);

    int do_verify = 0;
    int print_header = 0;
    for (int i = 4; i < argc; i++) {
        if (strcmp(argv[i], "--verify") == 0) do_verify = 1;
        if (strcmp(argv[i], "--header") == 0) print_header = 1;
    }

    if (print_header) {
        print_csv_header();
    }

    TimingResult timing = {0};
    double t_start_total = omp_get_wtime();

    // 1. Khoi tao du lieu (init_time)
    double t_start_init = omp_get_wtime();
    double *u = (double *)malloc(n * sizeof(double));
    double *v = (double *)malloc(n * sizeof(double));
    if (!u || !v) {
        fprintf(stderr, "[ERROR] Memory allocation failed for N = %zu\n", n);
        if (u) free(u);
        if (v) free(v);
        return 1;
    }

    for (size_t i = 0; i < n; i++) {
        u[i] = 1.0;
        v[i] = 2.0;
    }
    timing.init_time = omp_get_wtime() - t_start_init;
    timing.io_time = 0.0; // Khong doc ghi file

    // 2. Chay thuat toan (compute_time)
    double result = 0.0;
    double t_start_compute = omp_get_wtime();

    if (strcmp(method, "seq") == 0) {
        result = dot_product_seq(u, v, n);
    } else if (strcmp(method, "omp") == 0) {
        result = dot_product_omp(u, v, n, threads);
    } else {
        fprintf(stderr, "[ERROR] Unknown method: %s. Use 'seq' or 'omp'\n", method);
        free(u);
        free(v);
        return 1;
    }

    timing.compute_time = omp_get_wtime() - t_start_compute;
    timing.total_time = omp_get_wtime() - t_start_total;

    // 3. Kiem chung ket qua (nam ngoai vung tinh thoi gian benchmark)
    int verified = 1;
    if (do_verify) {
        double expected = 2.0 * (double)n;
        verified = verify_dot_product(expected, result, 1e-6);
    }

    // 4. Xuat dong CSV
    print_csv_row("a1_dot", method, n, 0, "none", threads, timing, verified);

    free(u);
    free(v);
    return 0;
}