// Histogram song song bằng OpenMP atomic
// Build: g++ -O2 -fopenmp -std=c++17 -o build/hist_atomic src/hist_atomic.cpp
// Bản đối chứng không atomic (cố ý có race condition):
//        g++ -O2 -fopenmp -std=c++17 -DNO_ATOMIC -o build/hist_noatomic src/hist_atomic.cpp
// Chạy:  ./build/hist_atomic N K T dist [reps]
//        dist = uniform | skewed, reps mặc định 5

#include <omp.h>

#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <random>
#include <string>
#include <vector>

// Seed cố định để mọi phương án dùng cùng dữ liệu đầu vào
static const unsigned SEED = 12345u;

// Sinh dữ liệu: uniform = đều trong [0, K-1];
// skewed = 90% phần tử là 0, 10% còn lại đều trong [1, K-1]
static std::vector<int> generate_data(long long N, int K, const std::string& dist) {
    std::vector<int> data(N);
    std::mt19937 rng(SEED);
    if (dist == "uniform") {
        std::uniform_int_distribution<int> u(0, K - 1);
        for (long long i = 0; i < N; ++i) data[i] = u(rng);
    } else {
        std::uniform_real_distribution<double> p(0.0, 1.0);
        std::uniform_int_distribution<int> u(1, std::max(1, K - 1));
        for (long long i = 0; i < N; ++i) {
            if (K == 1 || p(rng) < 0.9) data[i] = 0;
            else data[i] = u(rng);
        }
    }
    return data;
}

// Bản tuần tự: dùng làm ground truth
static void hist_sequential(const std::vector<int>& data, std::vector<long long>& hist) {
    std::fill(hist.begin(), hist.end(), 0LL);
    const long long N = (long long)data.size();
    for (long long i = 0; i < N; ++i) hist[data[i]]++;
}

// Bản song song: mỗi lần cập nhật bin được bảo vệ bằng omp atomic.
// Biên dịch với -DNO_ATOMIC để bỏ atomic (bản đối chứng race condition, cố ý sai).
#ifdef NO_ATOMIC
static const char* METHOD = "noatomic";
#else
static const char* METHOD = "atomic";
#endif

static void hist_atomic(const std::vector<int>& data, std::vector<long long>& hist, int T) {
    std::fill(hist.begin(), hist.end(), 0LL);
    const long long N = (long long)data.size();
    const int* d = data.data();
    long long* h = hist.data();
#pragma omp parallel for schedule(static) num_threads(T)
    for (long long i = 0; i < N; ++i) {
#ifndef NO_ATOMIC
#pragma omp atomic
#endif
        h[d[i]]++;
    }
}

// Thống kê thời gian: median, min, max và độ phân tán (std, IQR)
struct Stats {
    double median, min, max, std, iqr;
};

// Phân vị q ∈ [0,1] trên mảng đã sắp xếp, nội suy tuyến tính (giống numpy mặc định)
static double quantile_sorted(const std::vector<double>& v, double q) {
    double pos = q * (double)(v.size() - 1);
    size_t lo = (size_t)pos;
    size_t hi = std::min(lo + 1, v.size() - 1);
    double frac = pos - (double)lo;
    return v[lo] + frac * (v[hi] - v[lo]);
}

static Stats compute_stats(std::vector<double> v) {
    std::sort(v.begin(), v.end());
    size_t n = v.size();
    double med = quantile_sorted(v, 0.5);
    // Độ lệch chuẩn mẫu (chia n-1); bằng 0 nếu chỉ có 1 lần đo
    double mean = 0.0;
    for (double x : v) mean += x;
    mean /= (double)n;
    double ss = 0.0;
    for (double x : v) ss += (x - mean) * (x - mean);
    double sd = (n > 1) ? std::sqrt(ss / (double)(n - 1)) : 0.0;
    double iqr = quantile_sorted(v, 0.75) - quantile_sorted(v, 0.25);
    return {med, v.front(), v.back(), sd, iqr};
}

// Đồng hồ đo: steady_clock (omp_get_wtime trên MinGW chỉ có độ phân giải 1 ms)
using Clock = std::chrono::steady_clock;

static double elapsed_ms(Clock::time_point t0, Clock::time_point t1) {
    return std::chrono::duration<double, std::milli>(t1 - t0).count();
}

// Đo thời gian (ms) của một hàm: 1 lần warm-up rồi reps lần
template <typename F>
static Stats time_it(F f, int reps) {
    f();  // warm-up
    std::vector<double> times;
    times.reserve(reps);
    for (int r = 0; r < reps; ++r) {
        auto t0 = Clock::now();
        f();
        auto t1 = Clock::now();
        times.push_back(elapsed_ms(t0, t1));
    }
    return compute_stats(times);
}

static void usage(const char* prog) {
    std::fprintf(stderr, "Usage: %s N K T dist(uniform|skewed) [reps=5]\n", prog);
}

int main(int argc, char** argv) {
    // Đọc và kiểm tra tham số dòng lệnh
    if (argc < 5 || argc > 6) {
        usage(argv[0]);
        return 1;
    }
    long long N = std::atoll(argv[1]);
    int K = std::atoi(argv[2]);
    int T = std::atoi(argv[3]);
    std::string dist = argv[4];
    int reps = (argc == 6) ? std::atoi(argv[5]) : 5;

    if (N <= 0 || K <= 0 || T <= 0 || reps <= 0 || (dist != "uniform" && dist != "skewed")) {
        usage(argv[0]);
        return 1;
    }

    // Thông tin môi trường: số luồng tối đa và độ phân giải đồng hồ OpenMP
    std::printf("omp_max_threads=%d\n", omp_get_max_threads());
    std::printf("omp_wtick=%.3e s\n", omp_get_wtick());

    // Sinh dữ liệu, đo thời gian riêng
    auto g0 = Clock::now();
    std::vector<int> data = generate_data(N, K, dist);
    double gen_ms = elapsed_ms(g0, Clock::now());

    std::vector<long long> hist_seq(K), hist_par(K);

    // Đo bản tuần tự và bản atomic với cùng quy trình
    Stats seq = time_it([&] { hist_sequential(data, hist_seq); }, reps);
    Stats par = time_it([&] { hist_atomic(data, hist_par, T); }, reps);

    // So sánh kết quả với ground truth
    bool correct = (hist_seq == hist_par);
    const char* ok = correct ? "YES" : "NO";

    std::printf("method=%s dist=%s N=%lld K=%d T=%d reps=%d\n", METHOD, dist.c_str(), N, K, T,
                reps);
    std::printf("gen_ms=%.3f\n", gen_ms);
    std::printf("seq    : median=%.3f ms min=%.3f ms max=%.3f ms std=%.3f ms iqr=%.3f ms\n",
                seq.median, seq.min, seq.max, seq.std, seq.iqr);
    std::printf("%-8s: median=%.3f ms min=%.3f ms max=%.3f ms std=%.3f ms iqr=%.3f ms\n", METHOD,
                par.median, par.min, par.max, par.std, par.iqr);
    std::printf("speedup(median)=%.3f\n", par.median > 0 ? seq.median / par.median : 0.0);
#ifdef NO_ATOMIC
    // Lần chạy cuối của bản không atomic: tổng các bin so với N
    long long sum = 0;
    for (long long x : hist_par) sum += x;
    std::printf("sum(hist)=%lld N=%lld lost_updates=%lld lost_pct=%.2f%%\n", sum, N, N - sum,
                100.0 * (double)(N - sum) / (double)N);
#endif
    std::printf("correct=%s\n", ok);

    // Dòng CSV duy nhất để script gom kết quả. Thứ tự cột:
    // method,dist,N,K,T,median_ms,min_ms,max_ms,std_ms,iqr_ms,seq_median_ms,correct
    std::printf("CSV,%s,%s,%lld,%d,%d,%.3f,%.3f,%.3f,%.3f,%.3f,%.3f,%s\n", METHOD, dist.c_str(), N,
                K, T, par.median, par.min, par.max, par.std, par.iqr, seq.median, ok);

    return correct ? 0 : 2;
}
