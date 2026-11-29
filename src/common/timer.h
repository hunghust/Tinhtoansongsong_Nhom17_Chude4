#ifndef TIMER_H
#define TIMER_H

#include <stdio.h>
#include <omp.h>

typedef struct {
    double init_time;     // Thoi gian cap phat bo nho + khoi tao mang
    double io_time;       // Thoi gian doc/ghi file (neu co)
    double compute_time;  // Chi do rieng phan tinh toan thuat toan
    double total_time;    // Tong thoi gian tu dau den cuoi chuong trinh
} TimingResult;

// In dong tieu de CSV (chi goi 1 lan o dau file CSV)
static inline void print_csv_header(void) {
    printf("task,method,n,bins,dist,threads,init_s,io_s,compute_s,total_s,verified\n");
}

// In dong ket qua thuc nghiem theo chuan CSV
static inline void print_csv_row(const char *task, const char *method, 
                                 size_t n, int bins, const char *dist, 
                                 int threads, TimingResult t, int verified) {
    printf("%s,%s,%zu,%d,%s,%d,%.6f,%.6f,%.6f,%.6f,%d\n",
           task, method, n, bins, dist, threads,
           t.init_time, t.io_time, t.compute_time, t.total_time, verified);
}

#endif // TIMER_H