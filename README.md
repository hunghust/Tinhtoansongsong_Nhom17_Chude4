# Bài Tập Lớn Tính Toán Song Song (2026-1)

## 1. Thông tin nhóm
- **Nhóm:** 17
- **Đề tài riêng:** Chủ đề 4 - Histogram song song cho dữ liệu lớn
- **Bài chung:** A1 - Tính tích vô hướng của 2 vector
- **Thành viên:**
  1. Nguyễn Trí Hùng (MSSV: 20237339) — Trưởng nhóm
  2. Triệu Tiến Thành (MSSV: 20237390)
  3. Kim Duy Vương (MSSV: 20237410)

## 2. Môi trường thực nghiệm
- **Hệ điều hành:** Windows 10 Pro 64-bit
- **CPU:** Intel(R) Core(TM) i5-3337U CPU @ 1.80GHz (2 Cores / 4 Logical Processors)
- **Bộ nhớ đệm:** L1 128 KB, L2 512 KB, L3 3.0 MB
- **RAM:** 4.0 GB DDR3 (1600 MHz)
- **Trình biên dịch:** GCC (MinGW-w64) bản 64-bit
- **Cờ tối ưu biên dịch:** `-O3 -fopenmp -Wall`

## 3. Quy chuẩn thực nghiệm
- **Thiết lập dữ liệu:**
  - Bài A1: Khảo sát 03 kích thước $N \in \{5 \times 10^6, 25 \times 10^6, 60 \times 10^6\}$ phần tử `double`.
  - Bài Histogram: Khảo sát 03 kích thước $N \in \{10 \times 10^6, 50 \times 10^6, 250 \times 10^6\}$ phần tử `int`.
  - Khảo sát số bin thay đổi: $K \in \{64, 256, 4096\}$.
  - Khảo sát 02 dạng phân phối: Đều (Uniform) và Lệch (Skewed 90% tập trung vào bin 0).
- **Cấu hình & Số lần chạy:**
  - Kiểm thử bản tuần tự và các bản song song qua các mức luồng: 1, 2, 3, 4 threads.
  - Mỗi cấu hình chạy lặp lại ít nhất 05 lần (tổng 885 lần đo, 100% đạt `verified = 1`).
  - Đo tách bạch 4 mốc: Thời gian khởi tạo (`init`), I/O (`io`), tính toán (`compute`) và tổng (`total`).
- **Xử lý thống kê:**
  - Tính Median và độ phân tán (Min-Max, IQR, Độ lệch chuẩn) cho thời gian tính toán.
  - Tính Speedup và Efficiency dựa trên Median thời gian tính toán tuần tự và song song.

## 4. Hướng dẫn biên dịch và tái lập thực nghiệm
1. **Biên dịch mã nguồn C/OpenMP:**
   ```bat
   .\build.bat
   ```
   Tạo ra hai file thực thi `bin\a1.exe` và `bin\hist.exe`.
2. **Kiểm thử nhanh với bộ dữ liệu mẫu:**
   ```bat
   .\bin\hist.exe seq --file data/sample_small.txt data/sample_small_expected.txt 1
   .\bin\hist.exe atomic --file data/sample_small.txt data/sample_small_expected.txt 4
   .\bin\hist.exe reduction --file data/sample_small.txt data/sample_small_expected.txt 4
   ```
3. **Chạy toàn bộ ma trận benchmark (xuất `results/benchmark_results.csv`):**
   ```bat
   python scripts/run_benchmarks.py
   ```
4. **Tổng hợp thống kê và vẽ 4 biểu đồ (xuất `results/summary_metrics.csv` và `results/plots/*.png`):**
   ```bat
   python scripts/plot_results.py
   ```

## 5. Cấu trúc thư mục chính
- `src/common/`: Tiện ích đo thời gian (`timer.h`), kiểm chứng (`verify.h`) và sinh/đọc dữ liệu (`data_gen.h/.c`).
- `src/a1_dot_product/`: Mã nguồn Bài chung A1 (`dot_seq.c`, `dot_omp.c`, `main_a1.c`).
- `src/histogram/`: Mã nguồn Chủ đề 4 (`hist_seq.c`, `hist_atomic.c`, `hist_reduction.c`, `main_hist.c`).
- `docs/`: Tài liệu thiết kế PCAM (`pcam_a1.md`, `pcam_atomic.md`, `pcam_reduction.md`).
- `scripts/`: Script chạy benchmark tự động (`run_benchmarks.py`) và thống kê/vẽ biểu đồ (`plot_results.py`).
- `results/`: Dữ liệu đo thô (`benchmark_results.csv`), bảng tổng hợp (`summary_metrics.csv`) và 4 biểu đồ (`plots/`).