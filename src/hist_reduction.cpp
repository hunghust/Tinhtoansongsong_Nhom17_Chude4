// Thuật toán: Local Bin + Reduction 

#include <omp.h>
#include <iostream>
#include <vector>
#include <string>
#include <cstdlib>

// Gọi các thư viện C của nhóm

    #include "common/data_gen.h"
    #include "common/timer.h"
    #include "common/verify.h"

// Bản đếm tuần tự dùng làm đáp án chuẩn để kiểm tra
void hist_sequential(const int* data, size_t N, long long* hist) {
    for (size_t i = 0; i < N; ++i) {
        hist[data[i]]++;
    }
}

int main(int argc, char** argv) {
    if (argc < 5) {
        std::cerr << "Usage: " << argv[0] << " <N> <K> <Threads> <uniform|skewed>\n";
        return 1;
    }
    
    size_t N = std::stoull(argv[1]);
    int K = std::stoi(argv[2]);
    int num_threads = std::stoi(argv[3]);
    std::string dist = argv[4];

    double t_start_total = omp_get_wtime();

    // 1. SINH DỮ LIỆU
    double t_start_init = omp_get_wtime();
    int* data = (int*)malloc(N * sizeof(int));
    uint32_t seed = 12345;
    
    if (dist == "uniform") {
        generate_uniform_int(data, N, K, seed);
    } else {
        generate_skewed_int(data, N, K, 0.9, seed); // 90% lệch
    }
    
    std::vector<long long> global_bin(K, 0);
    double init_time = omp_get_wtime() - t_start_init;

    // 2. TÍNH TOÁN SONG SONG (LOCAL REDUCTION)
    double t_start_compute = omp_get_wtime();
    long long* g_bin = global_bin.data();

    #pragma omp parallel num_threads(num_threads)
    {
        // Khởi tạo mảng đếm riêng cho từng luồng (Tránh False Sharing)
        std::vector<long long> local_bin(K, 0);
        long long* l_bin = local_bin.data();
        
        // Đếm song song không dùng atomic
        #pragma omp for nowait
        for (size_t i = 0; i < N; ++i) {
            l_bin[data[i]]++;
        }
        
        // Gộp kết quả các luồng vào mảng tổng
        #pragma omp critical
        {
            for (int k = 0; k < K; ++k) {
                g_bin[k] += l_bin[k];
            }
        }
    }
    double compute_time = omp_get_wtime() - t_start_compute;

    // 3. KIỂM TRÁ TÍNH ĐÚNG ĐẮN
    std::vector<long long> expected_bin(K, 0);
    hist_sequential(data, N, expected_bin.data());
    int verified = verify_histogram(expected_bin.data(), global_bin.data(), K, N);

    double total_time = omp_get_wtime() - t_start_total;

    // 4. IN KẾT QUẢ ĐỂ SCRIPT PYTHON ĐỌC
    TimingResult tr = {init_time, 0.0, compute_time, total_time};
    print_csv_row("histogram", "reduction", N, K, dist.c_str(), num_threads, tr, verified);

    free(data);
    return (verified == 1) ? 0 : 2;
}